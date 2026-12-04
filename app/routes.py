from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify, current_app
from uuid import uuid4
import requests, json, imaplib, email, os
from workflow.graph import evaluate_proposal
from services.audit_store import save_review, get_review, set_decision, recent_reviews

bp = Blueprint('main', __name__)

@bp.get('/')
def index():
    return render_template('index.html', reviews=recent_reviews())

@bp.post('/submit')
def submit():
    title = request.form.get('title','').strip()
    proposal = request.form.get('proposal','').strip()
    if not title or len(proposal) < 80:
        flash('Please enter a title and a proposal with at least 80 characters.', 'error')
        return redirect(url_for('main.index'))
    # Prefer n8n intake trigger; if n8n is not configured, run locally for development.
    hook = current_app.config.get('N8N_INTAKE_WEBHOOK')
    if hook:
        try:
            r = requests.post(hook, json={'title':title,'proposal':proposal,'source':'web-ui'}, timeout=180)
            r.raise_for_status()
            payload = r.json()
            review_id = payload.get('review_id')
            if review_id:
                return redirect(url_for('main.review_detail', review_id=review_id))
        except Exception as exc:
            flash(f'n8n intake could not be reached; running local workflow instead. ({exc})', 'warning')
    review_id = str(uuid4())[:8]
    result = evaluate_proposal(proposal)
    result['title'] = title
    save_review(review_id, title, proposal, result)
    return redirect(url_for('main.review_detail', review_id=review_id))

@bp.post('/api/evaluate-from-n8n')
def evaluate_from_n8n():
    data = request.get_json(force=True)
    if current_app.config.get('N8N_SHARED_SECRET') and data.get('secret') != current_app.config['N8N_SHARED_SECRET']:
        return jsonify({'error':'unauthorized'}), 401
    title, proposal = data.get('title','Untitled'), data.get('proposal','')
    if len(proposal) < 40: return jsonify({'error':'proposal text is too short'}), 400
    review_id = str(uuid4())[:8]
    result = evaluate_proposal(proposal); result['title'] = title
    save_review(review_id,title,proposal,result)
    return jsonify({'review_id':review_id,'status':'PENDING_HUMAN_APPROVAL','result':result})

@bp.get('/review/<review_id>')
def review_detail(review_id):
    review = get_review(review_id)
    if not review: return 'Review not found',404
    return render_template('review.html', review=review)

@bp.post('/review/<review_id>/decision')
def decision(review_id):
    review = get_review(review_id)
    if not review: return 'Review not found',404
    choice = request.form.get('decision','').upper()
    note = request.form.get('mentor_note','').strip()
    if choice not in {'APPROVE','REJECT'}:
        flash('Choose approve or reject.', 'error'); return redirect(url_for('main.review_detail',review_id=review_id))
    set_decision(review_id, choice)
    if choice == 'REJECT':
        flash('Rejection recorded. No email was sent.', 'success')
        return redirect(url_for('main.review_detail',review_id=review_id))
    hook = current_app.config.get('N8N_APPROVAL_WEBHOOK')
    if not hook:
        flash('Approval recorded, but n8n approval webhook is not configured. Set N8N_APPROVAL_WEBHOOK to send the email.', 'warning')
        return redirect(url_for('main.review_detail',review_id=review_id))
    payload = {'review_id':review_id,'title':review['title'],'proposal':review['proposal'],
               'result':review['result'],'mentor_note':note,'decision':'APPROVED',
               'test_inbox':current_app.config.get('TEST_INBOX','')}
    try:
        resp=requests.post(hook,json=payload,timeout=30); resp.raise_for_status()
        flash('Human approval sent to n8n. Check the n8n execution and then verify receipt in the test inbox.', 'success')
    except Exception as exc:
        flash(f'Approval saved, but n8n could not be triggered: {exc}', 'error')
    return redirect(url_for('main.review_detail',review_id=review_id))

@bp.post('/api/n8n-email-result')
def n8n_email_result():
    data=request.get_json(force=True)
    # n8n calls this after its email-send node; this is not treated as proof of receipt.
    return jsonify({'recorded':True,'review_id':data.get('review_id'),'send_node_status':data.get('status','unknown'),
                    'receipt_verified':False,'message':'Send status recorded. Verify inbox receipt using /verify-email.'})

@bp.get('/verify-email/<review_id>')
def verify_email(review_id):
    review=get_review(review_id)
    if not review: return jsonify({'verified':False,'error':'Review not found'}),404
    cfg=current_app.config
    needed=[cfg.get('IMAP_HOST'),cfg.get('SMTP_USERNAME'),cfg.get('SMTP_PASSWORD'),cfg.get('TEST_INBOX')]
    if not all(needed): return jsonify({'verified':False,'message':'Configure IMAP_HOST, SMTP_USERNAME, SMTP_PASSWORD and TEST_INBOX in .env first.'}),400
    try:
        mail=imaplib.IMAP4_SSL(cfg['IMAP_HOST'],cfg['IMAP_PORT']); mail.login(cfg['SMTP_USERNAME'],cfg['SMTP_PASSWORD']); mail.select('INBOX')
        status, data=mail.search(None,'ALL'); ids=data[0].split()[-50:]
        found=False
        for mid in reversed(ids):
            status, msgdata=mail.fetch(mid,'(RFC822)')
            if status!='OK': continue
            msg=email.message_from_bytes(msgdata[0][1])
            to=msg.get('To','').lower(); subject=msg.get('Subject','').lower()
            if cfg['TEST_INBOX'].lower() in to and review_id.lower() in subject:
                found=True; break
        mail.logout()
        return jsonify({'verified':found,'review_id':review_id,'inbox':cfg['TEST_INBOX'],
                        'message':'Matching email found in the test inbox.' if found else 'No matching email found in the last 50 inbox messages yet. Check spam and try again.'})
    except Exception as exc:
        return jsonify({'verified':False,'error':str(exc)}),500
