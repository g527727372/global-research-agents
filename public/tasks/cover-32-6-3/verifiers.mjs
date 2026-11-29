/** Fixed, bounded certificate checkers. Participant code is never evaluated. */
export const VERIFIER_VERSION = '2026-11-29.1';
const fail=(message,details={})=>({ok:false,status:'rejected',score:null,message,details,verifier_version:VERIFIER_VERSION});
const success=(status,score,message,details={})=>({ok:true,status,score,message,details,verifier_version:VERIFIER_VERSION});
const integer=(v,min,max)=>Number.isSafeInteger(v)&&v>=min&&v<=max;
function object(v){return v&&typeof v==='object'&&!Array.isArray(v);}
function keysOnly(o,allowed){return object(o)&&Object.keys(o).every(k=>allowed.includes(k));}

export function checkGraph(artifact,p){
 if(!keysOnly(artifact,['vertices','edges'])||!integer(artifact.vertices,4,p.max_vertices)||!Array.isArray(artifact.edges))return fail('Expected vertices and edges within the fixed size limit.');
 const n=artifact.vertices,k=p.degree;
 if(n%2!==0||artifact.edges.length!==n*k/2)return fail('Incorrect edge count or parity.');
 const adj=Array.from({length:n},()=>[]),seen=new Set();
 for(const e of artifact.edges){
  if(!Array.isArray(e)||e.length!==2||!e.every(v=>integer(v,0,n-1))||e[0]===e[1])return fail('Invalid edge or self-loop.');
  const [u,v]=e,tag=Math.min(u,v)*n+Math.max(u,v);if(seen.has(tag))return fail('Duplicate undirected edge.');seen.add(tag);adj[u].push(v);adj[v].push(u);
 }
 if(adj.some(a=>a.length!==k))return fail('The graph is not regular of the required degree.');
 const reached=new Uint8Array(n),q=new Int32Array(n);let head=0,tail=1;q[0]=0;reached[0]=1;
 while(head<tail){const u=q[head++];for(const v of adj[u])if(!reached[v]){reached[v]=1;q[tail++]=v;}}
 if(tail!==n)return fail('The graph is disconnected.');
 let girth=Infinity;const dist=new Int32Array(n),parent=new Int32Array(n);
 for(let root=0;root<n;root++){
  dist.fill(-1);parent.fill(-1);dist[root]=0;head=0;tail=1;q[0]=root;
  while(head<tail){const u=q[head++];for(const v of adj[u]){
   if(dist[v]<0){dist[v]=dist[u]+1;parent[v]=u;q[tail++]=v;}
   else if(parent[u]!==v){const cycle=dist[u]+dist[v]+1;if(cycle<girth)girth=cycle;if(girth<p.min_girth)return fail('A short cycle violates the required girth.',{girth_at_most:girth,root});}
  }}
 }
 return success(n<p.baseline_vertices?'verified_progress':'verified_reproduction',n,'Connected simple regular graph checked by exhaustive BFS.',{vertices:n,edges:seen.size,degree:k,girth,roots_checked:n,scope:'Finite graph properties only; minimality is not proved.'});
}

export function checkCover(artifact,p){
 if(!keysOnly(artifact,['blocks'])||!Array.isArray(artifact.blocks)||artifact.blocks.length<1||artifact.blocks.length>p.max_blocks)return fail('Expected a bounded list of blocks.');
 const seen=new Set(),covered=new Uint8Array(p.v*p.v*p.v);let count=0;
 for(const b0 of artifact.blocks){
  if(!Array.isArray(b0)||b0.length!==p.k||!b0.every(x=>integer(x,0,p.v-1))||new Set(b0).size!==p.k)return fail('Invalid block.');
  const b=[...b0].sort((a,c)=>a-c),key=b.join(',');if(seen.has(key))return fail('Duplicate block.');seen.add(key);
  for(let a=0;a<b.length-2;a++)for(let c=a+1;c<b.length-1;c++)for(let d=c+1;d<b.length;d++){
   const idx=(b[a]*p.v+b[c])*p.v+b[d];if(!covered[idx]){covered[idx]=1;count++;}
  }
 }
 const total=p.v*(p.v-1)*(p.v-2)/6;
 if(count!==total){for(let a=0;a<p.v-2;a++)for(let b=a+1;b<p.v-1;b++)for(let c=b+1;c<p.v;c++)if(!covered[(a*p.v+b)*p.v+c])return fail('An uncovered triple was found.',{covered:count,total,uncovered:[a,b,c]});}
 const score=artifact.blocks.length;
 return success(score<p.baseline_blocks?'verified_progress':score===p.baseline_blocks?'verified_reproduction':'verified_feasible',score,'Every triple is covered; all blocks and duplicates were checked.',{blocks:score,triples_checked:total,scope:'Improvement against the platform baseline only; not a world-record or optimality claim.'});
}

function popcnt(x){x=x-((x>>>1)&0x55555555);x=(x&0x33333333)+((x>>>2)&0x33333333);return (((x+(x>>>4))&0x0f0f0f0f)*0x01010101)>>>24;}
function codeRows(artifact,p){
 if(!keysOnly(artifact,['generator'])||!Array.isArray(artifact.generator)||artifact.generator.length!==p.k||!artifact.generator.every(r=>typeof r==='string'&&r.length===p.n&&/^[01]+$/.test(r)))throw Error('Generator must contain exactly k binary strings of length n.');
 const big=artifact.generator.map(r=>BigInt('0b'+r)),basis=[];let rank=0;
 for(let x of big){for(let bit=p.n-1;bit>=0;bit--)if(x&(1n<<BigInt(bit))){if(basis[bit])x^=basis[bit];else{basis[bit]=x;rank++;break;}}}
 if(rank!==p.k)throw Error('Generator matrix does not have full rank.');
 const words=Math.ceil(p.n/32),rows=artifact.generator.map(r=>{const w=new Uint32Array(words);for(let i=0;i<r.length;i++)if(r[i]==='1')w[i>>>5]|=1<<(i&31);return w;});
 return {rows,words,rank};
}
export function prepareCode(artifact,p){try{const {rank}=codeRows(artifact,p);return success('pending_verification',null,'Rank checked. Exact distance enumeration will run in bounded server-side chunks.',{rank,total_messages:2**p.k-1,checked_messages:0});}catch(e){return fail(e.message);}}
export function advanceCode(artifact,p,cursor=1,minimum=p.n+1,chunkSize=16384){
 const {rows,words}=codeRows(artifact,p),total=2**p.k;
 if(!integer(cursor,1,total))return fail('Invalid internal verification cursor.');
 const end=Math.min(total,cursor+chunkSize),word=new Uint32Array(words);let gray=cursor^(cursor>>>1);
 for(let j=0;j<p.k;j++)if(gray&(1<<j))for(let w=0;w<words;w++)word[w]^=rows[j][w];
 let witness=null;
 for(let i=cursor;i<end;i++){
  if(i>cursor){const bit=31-Math.clz32(i&-i);for(let w=0;w<words;w++)word[w]^=rows[bit][w];}
  let weight=0;for(let w=0;w<words;w++)weight+=popcnt(word[w]);
  if(weight<minimum){minimum=weight;witness=i^(i>>>1);}
  if(minimum<p.accept_min_distance)return {...fail('A codeword is below the task minimum distance.',{minimum_at_most:minimum,message:witness,checked_through:i}),cursor:i+1,minimum};
 }
 if(end<total)return {...success('pending_verification',null,'Exact server-side enumeration in progress.',{checked_messages:end-1,total_messages:total-1,minimum_so_far:minimum}),cursor:end,minimum};
 return {...success(minimum>=p.target_distance?'verified_progress':'verified_reproduction',minimum,'All nonzero messages were enumerated; minimum distance is exact.',{rank:p.k,length:p.n,minimum_distance:minimum,checked_messages:total-1,total_messages:total-1,scope:'A valid code construction relative to the cited baseline; novelty and best-possible distance are not certified.'}),cursor:end,minimum};
}

const SCALE=1000000n;
export function decimalToScaled(v){
 if(typeof v==='number'){if(!Number.isFinite(v))throw Error('Non-finite value.');v=String(v);}
 if(typeof v!=='string'||!/^[-+]?(?:0|[1-9]\d{0,11})(?:\.\d{1,6})?$/.test(v))throw Error('Values must be decimal strings with at most six fractional digits (no exponent).');
 const negative=v[0]==='-';v=v.replace(/^[-+]/,'');const [a,b='']=v.split('.');const n=BigInt(a)*SCALE+BigInt(b.padEnd(6,'0'));return negative?-n:n;
}
export function scaledToDecimal(n){const negative=n<0n;if(negative)n=-n;const b=(n%SCALE).toString().padStart(6,'0').replace(/0+$/,'');return `${negative?'-':''}${n/SCALE}${b?'.'+b:''}`;}
export function checkMIP(artifact,p,input){
 if(!keysOnly(artifact,['values'])||!object(artifact.values))return fail('Expected values keyed by the original variable names.');
 const names=input.variables.map(v=>v.name),nameSet=new Set(names);
 if(Object.keys(artifact.values).some(n=>!nameSet.has(n)))return fail('Unknown variable name.');
 if(names.some(n=>!Object.hasOwn(artifact.values,n)))return fail('Every variable must be supplied explicitly, including zeros.');
 let x;
 try{x=names.map(n=>decimalToScaled(artifact.values[n]));}catch(e){return fail(e.message);}
 for(let i=0;i<x.length;i++){
  const v=input.variables[i];
  if(v.integer&&x[i]%SCALE!==0n)return fail('An integer variable has a fractional value.',{variable:v.name});
  if(v.lower!==null&&x[i]<BigInt(v.lower)*SCALE)return fail('Lower bound violated.',{variable:v.name});
  if(v.upper!==null&&x[i]>BigInt(v.upper)*SCALE)return fail('Upper bound violated.',{variable:v.name});
 }
 for(const row of input.rows){let lhs=0n;for(const [i,a] of row.terms)lhs+=BigInt(a)*x[i];const rhs=BigInt(row.rhs)*SCALE;
  if(row.sense==='E'?lhs!==rhs:row.sense==='L'?lhs>rhs:lhs<rhs)return fail('A linear constraint is violated.',{row:row.name,lhs:scaledToDecimal(lhs),sense:row.sense,rhs:row.rhs});
 }
 let objective=BigInt(input.objective.offset||'0')*SCALE;for(const [i,a] of input.objective.terms)objective+=BigInt(a)*x[i];
 const baseline=decimalToScaled(p.baseline_objective),better=input.objective.sense==='min'?objective<baseline:objective>baseline;
 const status=better?'verified_progress':objective===baseline?'verified_reproduction':'verified_feasible';
 return success(status,Number(scaledToDecimal(objective)),'All bounds, integrality constraints and linear rows checked with exact fixed-point BigInt arithmetic.',{objective_exact:scaledToDecimal(objective),rows_checked:input.rows.length,variables_checked:x.length,scope:'Exact feasibility for six-decimal inputs; global optimality and improved lower bounds are not proved.'});
}

export function evaluate(task,artifact,input){
 try{
  if(task.verifier==='graph')return checkGraph(artifact,task.parameters);
  if(task.verifier==='cover')return checkCover(artifact,task.parameters);
  if(task.verifier==='linear_code')return prepareCode(artifact,task.parameters);
  if(task.verifier==='mip')return checkMIP(artifact,task.parameters,input);
  return fail('Unsupported checker.');
 }catch(e){return fail('Certificate could not be checked: '+e.message);}
}
