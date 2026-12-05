import { NextRequest, NextResponse } from 'next/server';
import { API, accessToken, validCsrf } from '../../../lib/session';
export async function POST(request:NextRequest){
  // Reject unauthenticated and oversized requests before parsing multipart data.
  const access=accessToken();
  if(!access)return NextResponse.json({detail:'Sesión requerida'},{status:401});
  const origin=request.headers.get('origin');
  let sameOrigin=false;
  try{sameOrigin=!!origin&&new URL(origin).host===request.headers.get('host');}catch{}
  if(!sameOrigin)return NextResponse.json({detail:'Origen inválido'},{status:403});
  const length=Number(request.headers.get('content-length'));
  if(!Number.isSafeInteger(length)||length<=0||length>6*1024*1024)return NextResponse.json({detail:'Archivo demasiado grande'},{status:413});
  const form=await request.formData();
  if(!validCsrf(request,String(form.get('_csrf')||'')))return NextResponse.json({detail:'Confirmación CSRF inválida'},{status:403});
  const docType=String(form.get('doc_type')||'');const file=form.get('file');
  if(!['id_front','id_back','proof_address','selfie'].includes(docType)||!(file instanceof File))return NextResponse.json({detail:'Documento inválido'},{status:422});
  if(file.size>5*1024*1024)return NextResponse.json({detail:'Archivo demasiado grande'},{status:413});
  const upstream=new FormData();upstream.set('file',file);
  const response=await fetch(`${API}/api/kyc/documents/${docType}`,{method:'POST',cache:'no-store',headers:{Authorization:`Bearer ${access}`,'X-Demo-Confirm':'true'},body:upstream});
  if(!response.ok)return NextResponse.json({detail:'No se pudo guardar el documento'},{status:response.status});
  return NextResponse.redirect(new URL('/app/verification',request.url),303);
}
