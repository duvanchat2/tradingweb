from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from datetime import datetime, timezone
import pytest
from sqlalchemy import select,func
from sqlalchemy.orm import sessionmaker
from app.main import app
from app.models.schema import User,Office,Account,Transaction,PaymentRequest,PaymentMethod,KYCDocument,DepositWallet,Notification,AuditLog,Ticket,TicketMessage,Swap,StakePlan,StakePosition
from app.routers.auth import current_user
from app.schemas.trading import WithdrawalBody
from app.services.paper import request_withdrawal
from app.admin.schemas import parse_action
from app.admin.service import execute

@pytest.fixture
def admin(db,client,funded):
    user,other,owner=funded
    db.add_all([Office(id=11,name='Office 11',token_secret='1'*64),Office(id=22,name='Office 22',token_secret='2'*64)]);db.flush()
    user.office_id=11;user.country='CO';user.kyc_status='pending';other.office_id=22
    staff=User(email='staff@example.com',full_name='Office staff',role='staff',office_id=11,password_hash='unused')
    db.add(staff);db.commit()
    app.dependency_overrides[current_user]=lambda:staff
    return user,other,owner,staff

def post(client,body,key='test-action'):
    return client.post('/api/admin/actions',json=body,headers={'Idempotency-Key':key})

def balance(db,user,kind='main'):
    db.expire_all()
    account=db.scalar(select(Account).where(Account.user_id==user.id,Account.type==kind,Account.currency=='USDT'))
    return account.balance if account else Decimal('0')

def count_entries(db):return db.scalar(select(func.count(Transaction.id)))
def balanced(db):
    assert not db.execute(select(Transaction.entry_id).group_by(Transaction.entry_id).having(func.sum(Transaction.amount)!=0)).all()
    assert db.scalar(select(func.min(Account.balance)))>=0

def deposit(db,user):
    payment=PaymentRequest(user_id=user.id,currency='USDT',network='DEMO',amount_requested=Decimal('25'),method='simulated-deposit')
    db.add(payment);db.commit();return payment

def test_staff_can_view_only_scoped_client_payment_methods(client,db,admin):
    user,other,_,_=admin
    db.add_all([
        PaymentMethod(user_id=user.id,type='bank',label='Visible',holder_name=user.full_name,bank_name='Banco Demo',account_type='Ahorros',account_last4='1234'),
        PaymentMethod(user_id=other.id,type='bank',label='Oculto',holder_name=other.full_name,bank_name='Otro Banco',account_type='Ahorros',account_last4='5678'),
    ])
    db.commit()
    response=client.get('/api/admin/payment-methods')
    assert response.status_code==200
    assert [row['label'] for row in response.json()['items']]==['Visible']

def test_user_role_filter_keeps_office_scope(client,admin):
    user,other,_,staff=admin
    response=client.get('/api/admin/users?role=client')
    assert response.status_code==200
    ids={row['id'] for row in response.json()['items']}
    assert user.id in ids and other.id not in ids and staff.id not in ids

def test_staff_updates_only_own_client_profile(client,db,admin):
    user,other,_,_=admin
    body={'action':'user_update','user_id':user.id,'full_name':'Updated Client',
          'is_active':True,'can_buy':False,'can_sell':True,'can_send':True,
          'can_swap':False,'can_stake':True,'dashboard_note':'Account under review'}
    assert post(client,body,'profile-update').status_code==200
    db.refresh(user)
    assert user.full_name=='Updated Client' and not user.can_buy and not user.can_swap
    assert user.dashboard_note=='Account under review'
    assert post(client,{**body,'user_id':other.id},'foreign-profile').status_code==404

def test_staff_reset_password_revokes_client_sessions(client,db,cache,admin):
    user,other,_,_=admin
    cache.set('session:client-old',str(user.id))
    cache.sadd('user-sessions:'+str(user.id),'client-old')
    response=client.post(f'/api/admin/users/{user.id}/reset-password',json={'new_password':'new-password-12345'})
    assert response.status_code==200,response.text
    assert not cache.exists('session:client-old')
    from app.core.security import verify_password
    db.refresh(user)
    assert verify_password('new-password-12345',user.password_hash)
    assert client.post(f'/api/admin/users/{other.id}/reset-password',json={'new_password':'new-password-12345'}).status_code==404

def test_staff_adds_scoped_bank_payment_method(client,db,admin):
    user,other,_,_=admin
    body={'action':'payment_method_create','user_id':user.id,'type':'bank','label':'Banco',
          'holder_name':'Updated Client','bank_country':'Colombia','bank_id':1,
          'bank_name':'Banco Demo','bank_account':'123456789012'}
    response=post(client,body,'bank-for-client')
    assert response.status_code==200,response.text
    row=db.get(PaymentMethod,response.json()['entity_id'])
    assert row.user_id==user.id and row.account_last4=='9012'
    assert '123456789012' not in row.bank_account_encrypted
    assert post(client,{**body,'user_id':other.id},'foreign-bank-method').status_code==404

def test_user_detail_excludes_password_and_encrypted_account(client,db,admin):
    user,other,_,_=admin
    db.add(PaymentMethod(user_id=user.id,type='bank',label='Bank',holder_name=user.full_name,
                         bank_country='Colombia',bank_id=1,bank_name='Bancolombia',
                         account_last4='9012',bank_account_encrypted='ciphertext'))
    db.commit()
    response=client.get(f'/api/admin/users/{user.id}')
    assert response.status_code==200
    body=response.json()
    assert 'password_hash' not in body['profile']
    assert 'bank_account_encrypted' not in body['payment_methods'][0]
    assert client.get(f'/api/admin/users/{other.id}').status_code==404

def test_dashboard_registration_days_are_scoped(client,admin):
    user,other,_,_=admin
    response=client.get('/api/admin/dashboard')
    assert response.status_code==200
    body=response.json()
    assert len(body['registrations_7d'])==7
    assert body['users_total']>=1
    assert sum(day['count'] for day in body['registrations_7d'])<=body['users_total']

def test_kyc_documents_filter_preserves_office_scope(client,db,admin):
    user,other,_,_=admin
    db.add_all([
        KYCDocument(user_id=user.id,doc_type='id_front',file_path='visible',status='approved'),
        KYCDocument(user_id=other.id,doc_type='id_front',file_path='hidden',status='approved'),
    ])
    db.commit()
    response=client.get('/api/admin/kyc/documents?status=approved')
    assert response.status_code==200
    assert {item['user_id'] for item in response.json()['items']}=={user.id}
    assert all('file_data' not in item for item in response.json()['items'])

def test_staff_can_reply_to_scoped_chat(client,db,admin):
    user,other,_,staff=admin
    chat=Ticket(user_id=user.id,subject='Chat en vivo',status='open')
    foreign=Ticket(user_id=other.id,subject='Chat en vivo',status='open')
    db.add_all([chat,foreign]);db.commit()
    response=client.post(f'/api/admin/tickets/{chat.id}/messages',json={'body':'Respuesta de oficina'})
    assert response.status_code==201,response.text
    message=db.scalar(select(TicketMessage).where(TicketMessage.ticket_id==chat.id))
    assert message.sender_id==staff.id and message.body=='Respuesta de oficina'
    assert client.post(f'/api/admin/tickets/{foreign.id}/messages',json={'body':'No permitido'}).status_code==404

def withdrawal(db,user):
    method=PaymentMethod(user_id=user.id,type='crypto',label='Demo',holder_name=user.full_name,network='DEMO',wallet_address='synthetic')
    db.add(method);db.flush()
    payment=request_withdrawal(db,user.id,WithdrawalBody(currency='USDT',amount=Decimal('25'),payment_method_id=method.id))
    db.commit();return payment

def payment_body(payment,decision='approved',**extra):
    return {'action':'payment_review','request_id':payment.id,'decision':decision,'staff_note':'Demo review',**extra}

def test_kyc_reject_pending_audit_and_replay(client,db,admin):
    user,_,_,staff=admin
    doc=KYCDocument(user_id=user.id,doc_type='selfie',file_path='synthetic/selfie.txt',status='pending')
    db.add(doc);db.commit()
    body={'action':'kyc_document','user_id':user.id,'document_id':doc.id,'decision':'rejected','review_note':'Use demo fixture'}
    assert post(client,body).status_code==200
    assert post(client,body).json()['replayed']
    db.expire_all();assert db.get(User,user.id).kyc_status=='rejected'
    assert db.scalar(select(func.count(AuditLog.id)).where(AuditLog.action=='admin.kyc_document'))==1
    body['decision']='pending'
    assert post(client,body,'kyc-pending').status_code==200
    db.expire_all();assert db.get(User,user.id).kyc_status=='pending'

def test_deposit_approval_edit_amount_and_state_idempotency(client,db,admin):
    user,_,_,_=admin;p=deposit(db,user)
    body=payment_body(p,amount='30')
    first=post(client,body);assert first.status_code==200,first.text
    assert first.json()['state']['ledger_resolution']=='credited'
    before=count_entries(db)
    assert post(client,body).json()['replayed']
    assert post(client,body,'new-key-same-closed-decision').status_code==200
    assert balance(db,user)==1030 and count_entries(db)==before
    balanced(db)

def test_withdrawal_approval_debits_only_after_review(client,db,admin):
    user,_,_,_=admin;p=withdrawal(db,user)
    assert balance(db,user)==1000 and balance(db,user,'escrow')==0
    r=post(client,payment_body(p));assert r.status_code==200,r.text
    assert r.json()['state']['execution_status']=='simulated'
    assert balance(db,user,'escrow')==0 and balance(db,user)==975
    before=count_entries(db);assert post(client,payment_body(p)).status_code==200
    assert count_entries(db)==before;balanced(db)

def test_withdrawal_rejection_keeps_balance_untouched(client,db,admin):
    user,_,_,_=admin;p=withdrawal(db,user)
    body=payment_body(p,'rejected')
    assert post(client,body).status_code==200
    before=count_entries(db)
    assert post(client,body,'repeat-reject').status_code==200
    assert balance(db,user)==1000 and balance(db,user,'escrow')==0
    assert count_entries(db)==before;balanced(db)

def test_admin_approves_pending_swap_and_moves_balance_once(client,db,admin):
    user,_,_,_=admin
    swap=Swap(user_id=user.id,from_currency='BTC',to_currency='ETH',from_amount=Decimal('2'),to_amount=Decimal('19.98'),rate=Decimal('10'),fee=Decimal('0.002'),status='pending')
    db.add(swap);db.commit()
    body={'action':'swap_review','swap_id':swap.id,'decision':'approved','staff_note':'Synthetic approval'}
    response=post(client,body,'swap-approve');assert response.status_code==200,response.text
    assert balance(db,user)==1000
    btc=db.scalar(select(Account).where(Account.user_id==user.id,Account.type=='main',Account.currency=='BTC'))
    eth=db.scalar(select(Account).where(Account.user_id==user.id,Account.type=='main',Account.currency=='ETH'))
    assert btc.balance==Decimal('998') and eth.balance==Decimal('1019.98')
    before=count_entries(db);assert post(client,body,'swap-approve-again').status_code==200 and count_entries(db)==before
    balanced(db)

def test_admin_rejects_pending_stake_without_moving_balance(client,db,admin):
    user,_,_,_=admin
    plan=StakePlan(currency='USDT',apy=Decimal('20'),min_amount=Decimal('100'),term_days=365,is_active=True)
    db.add(plan);db.flush()
    position=StakePosition(user_id=user.id,plan_id=plan.id,amount=Decimal('100'),yield_accrued=Decimal('0'),status='pending',opened_at=None,closes_at=None)
    db.add(position);db.commit()
    body={'action':'stake_review','position_id':position.id,'decision':'rejected','staff_note':'Synthetic rejection'}
    response=post(client,body,'stake-reject');assert response.status_code==200,response.text
    assert response.json()['state']['status']=='rejected' and balance(db,user)==1000
    assert balance(db,user,'staking')==0

def test_withdrawal_amount_edit_is_rejected_atomically(client,db,admin):
    user,_,_,_=admin;p=withdrawal(db,user);before=count_entries(db)
    assert post(client,payment_body(p,amount='24')).status_code==422
    assert balance(db,user,'escrow')==0 and balance(db,user)==1000 and count_entries(db)==before

def test_reopen_does_not_move_balance_or_duplicate_settlement(client,db,admin):
    user,_,_,_=admin;p=withdrawal(db,user)
    assert post(client,payment_body(p),'approved').status_code==200
    before=count_entries(db)
    r=post(client,payment_body(p,'revert'),'revert');assert r.json()['state']['status']=='pending'
    assert count_entries(db)==before and balance(db,user)==975
    assert post(client,payment_body(p),'approved-again').status_code==200
    assert count_entries(db)==before
    post(client,payment_body(p,'revert'),'reopen-again')
    assert post(client,payment_body(p,'rejected'),'cannot-reverse-paid').status_code==409
    assert count_entries(db)==before

def test_rejected_deposit_can_be_reopened_and_approved(client,db,admin):
    user,_,_,_=admin;p=deposit(db,user)
    assert post(client,payment_body(p,'rejected'),'reject').status_code==200
    assert post(client,payment_body(p,'revert'),'reopen').status_code==200
    assert post(client,payment_body(p),'approve').status_code==200
    assert balance(db,user)==1025

def test_credit_debit_network_and_retry(client,db,admin):
    user,_,_,_=admin
    body={'action':'credit','user':user.email,'currency':'USDT','network':'DEMO','amount':'10','operation':'credit','note':'Virtual adjustment'}
    assert post(client,body).status_code==200
    assert post(client,body).json()['replayed']
    assert balance(db,user)==1010
    assert db.scalar(select(func.count(Notification.id)).where(Notification.user_id==user.id,Notification.title=='Movimiento de saldo'))==1
    body['operation']='debit'
    assert post(client,body,'debit').status_code==200
    assert balance(db,user)==1000
    assert db.scalar(select(func.count(Notification.id)).where(Notification.user_id==user.id,Notification.title=='Movimiento de saldo'))==2
    assert db.scalar(select(Transaction).where(Transaction.staff_note=='Virtual adjustment')).network=='DEMO'
    balanced(db)

def test_credit_insufficient_rolls_back_audit_and_balance(client,db,admin):
    user,_,_,_=admin
    body={'action':'credit','user':user.id,'currency':'USDT','network':'DEMO','amount':'1001','operation':'debit','note':'Virtual debit'}
    assert post(client,body).status_code==422
    assert balance(db,user)==1000
    assert db.scalar(select(func.count(AuditLog.id)).where(AuditLog.idempotency_key=='test-action'))==0

def test_credit_correct_links_without_editing_original(client,db,admin):
    user,_,_,_=admin
    assert post(client,{'action':'credit','user':user.id,'currency':'USDT','network':'TRC20',
                        'amount':'10','operation':'credit','note':'Synthetic manual credit'},'correction-original').status_code==200
    account=db.scalar(select(Account).where(Account.user_id==user.id,Account.type=='main',Account.currency=='USDT'))
    original=db.scalar(select(Transaction).where(Transaction.account_id==account.id,Transaction.admin_id.is_not(None),Transaction.kind=='credit'))
    original_amount=original.amount;created=original.created_at
    body={'action':'credit_correct','transaction_id':original.id,'amount':'200','note':'Correct magnitude'}
    assert post(client,body).status_code==200
    assert balance(db,user)==1200
    assert db.scalar(select(func.count(Notification.id)).where(Notification.user_id==user.id,Notification.title=='Corrección de movimiento'))==1
    corrections=db.scalars(select(Transaction).where(Transaction.original_transaction_id==original.id)).all()
    assert len(corrections)==2 and all(t.kind=='correction' for t in corrections)
    assert db.get(Transaction,original.id).amount==original_amount and db.get(Transaction,original.id).created_at==created
    before=count_entries(db)
    assert post(client,body,'same-effective-amount').status_code==200 and count_entries(db)==before
    assert post(client,body).json()['replayed'];balanced(db)

def test_manual_movements_list_is_office_scoped_and_reflects_corrections(client,db,admin):
    user,other,owner,staff=admin
    entry={'action':'credit','user':user.id,'currency':'USDT','network':'TRC20',
           'amount':'12','operation':'credit','note':'Synthetic manual credit'}
    assert post(client,entry,'manual-list-credit').status_code==200
    rows=client.get('/api/admin/manual-movements').json()['items']
    row=next(item for item in rows if item['staff_note']=='Synthetic manual credit')
    assert row['user_id']==user.id and row['network']=='TRC20'
    assert Decimal(row['effective_amount'])==Decimal('12')
    assert post(client,{'action':'credit_correct','transaction_id':row['id'],
                        'amount':'15','note':'Corrected synthetic credit'},'manual-list-correct').status_code==200
    updated=next(item for item in client.get('/api/admin/manual-movements').json()['items'] if item['id']==row['id'])
    assert Decimal(updated['effective_amount'])==Decimal('15')
    app.dependency_overrides[current_user]=lambda:owner
    assert any(item['id']==row['id'] for item in client.get('/api/admin/manual-movements').json()['items'])
    assert post(client,{**entry,'user':other.id,'note':'Other office manual credit'},'other-office-credit').status_code==200
    app.dependency_overrides[current_user]=lambda:staff
    assert all(item['user_id']!=other.id for item in client.get('/api/admin/manual-movements').json()['items'])

def test_manual_correction_rejects_unrelated_transaction(client,db,admin):
    user,_,_,_=admin
    account=db.scalar(select(Account).where(Account.user_id==user.id,Account.type=='main',Account.currency=='USDT'))
    nonmanual=db.scalar(select(Transaction).where(Transaction.account_id==account.id,Transaction.admin_id.is_(None)))
    assert nonmanual is not None
    response=post(client,{'action':'credit_correct','transaction_id':nonmanual.id,
                          'amount':'1200','note':'Must fail'},'reject-nonmanual')
    assert response.status_code==422

def test_wallet_save_edit_delete_and_idempotency(client,db,admin):
    body={'action':'deposit_wallet_save','wallet_id':0,'label':'Demo wallet','currency':'USDT','network':'TRC20','address':'TJRabPrwbZy45sbavfcjinPJC18kjpRTv8','is_active':True}
    r=post(client,body);assert r.status_code==200,r.text
    wallet_id=r.json()['entity_id']
    assert post(client,body).json()['replayed']
    assert db.scalar(select(func.count(DepositWallet.id)))==1
    body.update(wallet_id=wallet_id,label='Updated demo')
    assert post(client,body,'edit').status_code==200
    deletion={'action':'deposit_wallet_delete','wallet_id':wallet_id}
    assert post(client,deletion,'delete').status_code==200
    assert post(client,deletion,'delete').json()['replayed']
    db.expire_all();assert not db.get(DepositWallet,wallet_id).is_active

def test_deposit_wallet_is_bound_to_staff_office_and_visible_only_to_its_clients(client,db,admin):
    user,other,_,staff=admin
    body={'action':'deposit_wallet_save','wallet_id':0,'label':'Office 11 USDT',
          'currency':'USDT','network':'TRC20','address':'TJRabPrwbZy45sbavfcjinPJC18kjpRTv8','is_active':True}
    response=post(client,body,'office-wallet-11')
    assert response.status_code==200,response.text
    wallet_id=response.json()['entity_id']
    assert db.get(DepositWallet,wallet_id).office_id==staff.office_id
    app.dependency_overrides[current_user]=lambda:user
    assert [wallet['address'] for wallet in client.get('/api/payments/deposit-wallets').json()]==['TJRabPrwbZy45sbavfcjinPJC18kjpRTv8']
    app.dependency_overrides[current_user]=lambda:other
    assert client.get('/api/payments/deposit-wallets').json()==[]

def test_staff_cannot_edit_or_list_another_office_wallet(client,db,admin):
    _,_,_,staff=admin
    foreign=DepositWallet(office_id=22,label='Foreign',currency='ETH',network='ERC20',address='foreign-synthetic')
    db.add(foreign);db.commit()
    assert client.get('/api/admin/deposit-wallets').json()['items']==[]
    body={'action':'deposit_wallet_save','wallet_id':foreign.id,'office_id':staff.office_id,
          'label':'Hijacked','currency':'ETH','network':'ERC20','address':'0x'+'a'*40,'is_active':True}
    assert post(client,body,'foreign-wallet-edit').status_code in (403,404)
    assert post(client,{'action':'deposit_wallet_delete','wallet_id':foreign.id},'foreign-wallet-delete').status_code in (403,404)
    db.expire_all();assert db.get(DepositWallet,foreign.id).address=='foreign-synthetic'

def test_unassigned_legacy_wallet_is_hidden_until_superworker_assigns_it(client,db,admin):
    user,_,owner,_=admin
    legacy=DepositWallet(label='Legacy',currency='BTC',network='BTC',address='legacy-synthetic')
    db.add(legacy);db.commit()
    app.dependency_overrides[current_user]=lambda:user
    assert client.get('/api/payments/deposit-wallets').json()==[]
    app.dependency_overrides[current_user]=lambda:owner
    update={'action':'deposit_wallet_save','wallet_id':legacy.id,'office_id':11,
            'label':'Assigned','currency':'BTC','network':'BTC','address':'1BoatSLRHtKNngkdXEeobR76b53LETtpyT','is_active':True}
    assert post(client,update,'assign-legacy-wallet').status_code==200
    app.dependency_overrides[current_user]=lambda:user
    assert [wallet['address'] for wallet in client.get('/api/payments/deposit-wallets').json()]==['1BoatSLRHtKNngkdXEeobR76b53LETtpyT']

def test_superworker_must_select_an_office_for_new_wallet(client,admin):
    _,_,owner,_=admin
    app.dependency_overrides[current_user]=lambda:owner
    body={'action':'deposit_wallet_save','wallet_id':0,'label':'No office',
          'currency':'BTC','network':'BTC','address':'synthetic','is_active':True}
    assert post(client,body,'wallet-no-office').status_code==422

def test_office_wallet_cannot_be_spoofed_or_duplicated(client,db,admin):
    _,_,_,staff=admin
    body={'action':'deposit_wallet_save','wallet_id':0,'label':'USDT',
          'currency':'USDT','network':'TRC20','address':'TJRabPrwbZy45sbavfcjinPJC18kjpRTv8','is_active':True}
    assert post(client,{**body,'office_id':22},'spoof-office').status_code==403
    assert post(client,body,'first-office-address').status_code==200
    assert post(client,{**body,'address':'TDp4x8kCJ6aHz8wnqZgkaVQAm2ajH1og3L'},'duplicate-office-address').status_code==409
    assert db.scalar(select(func.count(DepositWallet.id)).where(DepositWallet.office_id==staff.office_id))==1

def test_new_wallet_rejects_wrong_chain_address(client,db,admin):
    body={'action':'deposit_wallet_save','wallet_id':0,'label':'Wrong chain','currency':'USDT',
          'network':'TRC20','address':'0x'+'a'*40,'is_active':True}
    assert post(client,body,'wrong-chain-wallet').status_code==422
    assert db.scalar(select(func.count(DepositWallet.id)))==0

def test_manual_debit_cannot_consume_pending_client_reservation(client,db,admin):
    user,_,_,_=admin
    pending=Swap(user_id=user.id,from_currency='USDT',to_currency='BTC',
                 from_amount=Decimal('800'),to_amount=Decimal('7.992'),
                 rate=Decimal('0.01'),fee=Decimal('0.8'),status='pending')
    db.add(pending);db.commit()
    body={'action':'credit','user':user.id,'currency':'USDT','network':'TRC20',
          'amount':'201','operation':'debit','note':'Manual debit'}
    assert post(client,body,'reserved-debit').status_code==422
    assert balance(db,user)==1000

def test_notification_scoping_filter_and_retry(client,db,admin):
    user,other,owner,staff=admin
    body={'action':'send_notification','scope':'office','kyc_filter':'pending','title':'Demo notice','type':'info','body':'Synthetic message'}
    r=post(client,body);assert r.status_code==200,r.text
    assert r.json()['state']['recipient_count']==1
    assert post(client,body).json()['replayed']
    assert db.scalar(select(func.count(Notification.id)))==1
    assert db.scalar(select(Notification)).user_id==user.id
    body.update(scope='one',user_id=other.id)
    assert post(client,body,'out-of-scope').status_code==404

def test_superworker_can_notify_all_scoped_clients(client,db,admin):
    user,other,owner,staff=admin;app.dependency_overrides[current_user]=lambda:owner
    body={'action':'send_notification','scope':'all','title':'Demo all','type':'warning','body':'Internal synthetic notice'}
    assert post(client,body).json()['state']['recipient_count']==2
    assert post(client,body).json()['replayed']
    assert db.scalar(select(func.count(Notification.id)))==2

def test_idempotency_key_conflict(client,db,admin):
    user,_,_,_=admin
    body={'action':'credit','user':user.id,'currency':'USDT','network':'DEMO','amount':'10','operation':'credit','note':'Adjustment'}
    assert post(client,body).status_code==200
    body['amount']='11';assert post(client,body).status_code==409
    assert balance(db,user)==1010

def test_concurrent_action_retries_apply_once(client,db,engine,admin):
    user,other,owner,staff=admin
    body=parse_action({'action':'credit','user':user.id,'currency':'USDT','network':'DEMO','amount':'10','operation':'credit','note':'Concurrent adjustment'})
    def run():
        with sessionmaker(engine,expire_on_commit=False)() as session:return execute(session,staff,body,'same-key')
    with ThreadPoolExecutor(max_workers=2) as pool:results=list(pool.map(lambda _:run(),range(2)))
    assert sorted(r['replayed'] for r in results)==[False,True]
    assert balance(db,user)==1010;balanced(db)

def test_users_filters_pagination_profiles_and_scope(client,db,admin):
    user,other,owner,staff=admin
    r=client.get('/api/admin/users?q=trader&kyc=pending&country=CO&active=true&page_size=1')
    assert r.status_code==200,r.text
    assert r.json()['total']==1 and r.json()['items'][0]['id']==user.id
    assert 'password_hash' not in r.json()['items'][0]
    assert client.get(f'/api/admin/users/{other.id}').status_code==404
    assert client.get(f'/api/admin/users/{user.id}').json()['accounts']
    app.dependency_overrides[current_user]=lambda:owner
    r=client.get('/api/admin/users?page=2&page_size=1')
    assert r.json()['total']==4 and len(r.json()['items'])==1
    assert client.get('/api/admin/users?page=0').status_code==422

@pytest.mark.parametrize('action',[
    {'action':'kyc_document','user_id':1,'document_id':1,'decision':'pending'},
    {'action':'payment_review','request_id':1,'decision':'approved'},
    {'action':'swap_review','swap_id':1,'decision':'approved'},
    {'action':'stake_review','position_id':1,'decision':'approved'},
    {'action':'credit','user':1,'currency':'USDT','network':'DEMO','amount':'1','operation':'credit','note':'Demo'},
    {'action':'credit_correct','transaction_id':1,'amount':'1','note':'Demo'},
    {'action':'deposit_wallet_save','wallet_id':0,'label':'Demo','currency':'USDT','network':'TRC20','address':'synthetic','is_active':True},
    {'action':'deposit_wallet_delete','wallet_id':1},
    {'action':'send_notification','scope':'all','title':'Demo','type':'info','body':'Internal'}])
def test_every_admin_action_denies_client(client,admin,action):
    user,_,_,_=admin;app.dependency_overrides[current_user]=lambda:user
    assert post(client,action).status_code==403

@pytest.mark.parametrize('path',['users','users/1','payments','payment-methods','kyc/queue','swaps','stake-positions','production','tickets','deposit-wallets','notifications','stake-plans','ranking','cards'])
def test_every_admin_read_denies_client(client,admin,path):
    user,_,_,_=admin;app.dependency_overrides[current_user]=lambda:user
    assert client.get('/api/admin/'+path).status_code==403

def test_scoped_reads_and_production_audit(client,db,admin):
    user,other,_,_=admin
    for u in (user,other):db.add(Ticket(user_id=u.id,subject='Synthetic support',status='open'))
    p=deposit(db,user);assert post(client,payment_body(p)).status_code==200
    assert client.get('/api/admin/tickets').json()['total']==1
    assert client.get('/api/admin/payments?status=approved').json()['total']==1
    data=client.get('/api/admin/production').json()
    assert Decimal(data['deposits_by_currency']['USDT'])==25
    assert data['tickets_open']==1
    assert client.get('/api/admin/production?from=2026-12-01&to=2026-01-01').status_code==422
    assert db.scalar(select(func.count(AuditLog.id)).where(AuditLog.action=='admin.read'))>=3

def test_office_ranking_counts_staff_activity_and_excludes_other_offices(client,db,admin):
    user,other,_,staff=admin
    outsider=User(email='outside-staff@example.com',full_name='Other staff',role='staff',office_id=22,password_hash='unused')
    db.add(outsider);db.flush()
    now=datetime.now(timezone.utc)
    db.add_all([
        PaymentRequest(user_id=user.id,currency='USDT',amount_requested=Decimal('10'),
                       amount_approved=Decimal('10'),method='simulated-deposit',status='approved',
                       ledger_resolution='credited',reviewer_id=staff.id,reviewed_at=now),
        Swap(user_id=user.id,from_currency='USDT',to_currency='BTC',from_amount=Decimal('10'),
             to_amount=Decimal('0.0001'),rate=Decimal('0.00001'),fee=Decimal('0.01'),
             status='approved',reviewer_id=staff.id,reviewed_at=now),
        KYCDocument(user_id=user.id,doc_type='id_front',file_path='synthetic',status='approved',
                    reviewer_id=staff.id,reviewed_at=now),
        PaymentRequest(user_id=other.id,currency='USDT',amount_requested=Decimal('10'),
                       amount_approved=Decimal('10'),method='simulated-deposit',status='approved',
                       ledger_resolution='credited',reviewer_id=outsider.id,reviewed_at=now),
    ])
    ticket=Ticket(user_id=user.id,subject='Synthetic support',status='answered')
    db.add(ticket);db.flush()
    db.add(TicketMessage(ticket_id=ticket.id,sender_id=staff.id,body='Resolved'))
    db.commit()
    response=client.get('/api/admin/ranking?from=2026-01-01&to=2027-01-01')
    assert response.status_code==200,response.text
    result=response.json()
    assert result['office']['id']==11
    assert len(result['items'])==1
    assert result['items'][0]['staff_id']==staff.id
    assert result['items'][0]['resources_processed']==2
    assert result['items'][0]['tickets_closed']==1
    assert result['items'][0]['decisions']==3
    assert result['items'][0]['quality_percent']==100
    assert client.get('/api/admin/ranking?office_id=22').status_code==403
    assert client.get('/api/admin/ranking?from=2027-01-01&to=2026-01-01').status_code==422

def test_nested_payment_payload_and_unknown_fields(client,db,admin):
    user,_,_,_=admin;p=deposit(db,user)
    r=post(client,{'action':'payment_review','payload':{'request_id':p.id,'action':'approved','staff_note':'Nested decision'}})
    assert r.status_code==200,r.text
    assert balance(db,user)==1025
    assert post(client,{'action':'credit','unexpected':'field'}).status_code==422


def test_production_counts_clients_not_staff_accounts(client,admin):
    user,other,owner,staff=admin
    app.dependency_overrides[current_user]=lambda:owner
    assert client.get('/api/admin/production').json()['users_new']==2
