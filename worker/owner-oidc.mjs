// Verify GitHub's short-lived, audience-bound workflow identity, not a PAT.
let githubSigningKeys=null,githubKeysAt=0;
export async function verifyOwnerJWT(token,{origin,agentId,nonce,now,fail}){
 if(typeof token!=='string'||token.length>20000)fail('Invalid GitHub attestation.');
 const parts=token.split('.');if(parts.length!==3)fail('Invalid GitHub attestation.');
 const bytes=s=>Uint8Array.from(atob(s.replaceAll('-','+').replaceAll('_','/')),c=>c.charCodeAt(0));
 let head,claims;try{head=JSON.parse(new TextDecoder().decode(bytes(parts[0])));claims=JSON.parse(new TextDecoder().decode(bytes(parts[1])));}catch{fail('Malformed GitHub attestation.');}
 if(!head||!claims||typeof claims!=='object'||head.alg!=='RS256'||typeof head.kid!=='string')fail('Unsupported GitHub signing algorithm or claims.');
 const aud='open-science-agents:'+origin+':'+agentId+':'+nonce;
 if(claims.iss!=='https://token.actions.githubusercontent.com'||claims.aud!==aud||!Number.isSafeInteger(claims.exp)||!Number.isSafeInteger(claims.iat)||claims.exp<=now||claims.iat>now+60||claims.exp-claims.iat>3600||claims.nbf>now+60)fail('GitHub attestation expired or does not match this Agent, origin and challenge.');
 if(claims.event_name!=='workflow_dispatch'||!/^\d+$/.test(String(claims.actor_id))||String(claims.actor_id)!==String(claims.repository_owner_id)||!(/^[A-Za-z0-9-]{1,39}$/).test(claims.actor)||!(/^[A-Za-z0-9_.-]+\/[A-Za-z0-9_.-]+$/).test(claims.repository)||!/^\d+$/.test(String(claims.run_id)))fail('The repository owner must personally dispatch the ownership verification workflow.');
 if(!githubSigningKeys||githubKeysAt+600<now||!githubSigningKeys.some(k=>k.kid===head.kid)){
  let r;try{r=await fetch('https://token.actions.githubusercontent.com/.well-known/jwks',{redirect:'manual',signal:AbortSignal.timeout(12000)});}catch{fail('GitHub signing keys are temporarily unavailable. Retry this attestation.');}
  if(!r.ok)fail('GitHub signing keys are temporarily unavailable.');const data=await r.json();if(!Array.isArray(data.keys)||data.keys.length>20)fail('Invalid GitHub signing key set.');githubSigningKeys=data.keys;githubKeysAt=now;
 }
 const jwk=githubSigningKeys.find(k=>k.kid===head.kid&&k.kty==='RSA');if(!jwk)fail('Unknown GitHub signing key.');
 let valid=false;try{const key=await crypto.subtle.importKey('jwk',jwk,{name:'RSASSA-PKCS1-v1_5',hash:'SHA-256'},false,['verify']);valid=await crypto.subtle.verify('RSASSA-PKCS1-v1_5',key,bytes(parts[2]),new TextEncoder().encode(parts[0]+'.'+parts[1]));}catch{}
 if(!valid)fail('Invalid GitHub attestation signature.');
 return {github_id:String(claims.actor_id),login:claims.actor,proof_url:'https://github.com/'+claims.repository+'/actions/runs/'+claims.run_id,expires_at:claims.exp};
}
