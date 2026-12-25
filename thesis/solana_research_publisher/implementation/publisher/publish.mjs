#!/usr/bin/env node
// Prototype: use only with an independently reviewed deployment and a dedicated Devnet key.
import {createHash} from 'node:crypto';
import {spawnSync} from 'node:child_process';
import {readFileSync,writeFileSync,renameSync,mkdirSync,openSync,writeSync,fsyncSync,closeSync,chmodSync} from 'node:fs';
import {fileURLToPath} from 'node:url';
import path from 'node:path';
import {AccountRole,address,appendTransactionMessageInstructions,createKeyPairSignerFromBytes,createSolanaRpc,createTransactionMessage,getBase64EncodedWireTransaction,getSignatureFromTransaction,getProgramDerivedAddress,getAddressEncoder,pipe,setTransactionMessageFeePayerSigner,setTransactionMessageLifetimeUsingBlockhash,signTransactionMessageWithSigners} from '@solana/kit';
const root=path.dirname(path.dirname(fileURLToPath(import.meta.url)));
const dir=process.env.RESEARCH_STATE_DIR || path.join(root,'state'); mkdirSync(dir,{recursive:true,mode:0o700}); chmodSync(dir,0o700);
const key=process.env.RESEARCH_KEYPAIR, program=process.env.RESEARCH_PROGRAM;
if(!key||!program) throw Error('Set RESEARCH_KEYPAIR and RESEARCH_PROGRAM; use dedicated Devnet-only keys');
const rpc=createSolanaRpc('https://api.devnet.solana.com');
if(await rpc.getGenesisHash().send()!=='EtWTRABZaYq6iMfeYKouRu166VU2xqa1wcaWoxPkrZBG')throw Error('Unexpected genesis hash');
const signer=await createKeyPairSignerFromBytes(Uint8Array.from(JSON.parse(readFileSync(key,'utf8'))));
const programAddress=address(program);
const [account]=await getProgramDerivedAddress({programAddress,seeds:[new TextEncoder().encode('research'),getAddressEncoder().encode(signer.address)]});
const pendingPath=path.join(dir,'pending.json');
const writeDurable=(p,v)=>{const tmp=p+'.tmp';let fd=openSync(tmp,'w',0o600);try{writeSync(fd,JSON.stringify(v)+'\n');fsyncSync(fd);}finally{closeSync(fd)}renameSync(tmp,p);let d=openSync(dir,'r');try{fsyncSync(d)}finally{closeSync(d)}};
const append=(name,v)=>{let fd=openSync(path.join(dir,name),'a',0o600);try{writeSync(fd,JSON.stringify(v)+'\n');fsyncSync(fd)}finally{closeSync(fd)}};
const readPending=()=>{try{return JSON.parse(readFileSync(pendingPath,'utf8'))}catch(e){if(e.code==='ENOENT')return null;throw e}};
const getState=async()=>{let x=await rpc.getAccountInfo(account,{encoding:'base64',commitment:'finalized'}).send();if(!x.value)throw Error('Research account missing: initialize first');if(x.value.owner!==programAddress)throw Error('Unexpected account owner');let b=Buffer.from(x.value.data[0],'base64');if(b.length!==2640||b.subarray(0,8).toString()!=='VRSNAP01')throw Error('Invalid account');const seq=b.readBigUInt64LE(40), length=b.readUInt32LE(124);if(seq>0n&&(length!==1256||createHash('sha256').update(b.subarray(128,1384)).digest('hex')!==b.subarray(48,80).toString('hex')))throw Error('Committed snapshot integrity mismatch');return {seq,source:seq>0n?b.readBigInt64LE(136):0n,hash:b.subarray(48,80).toString('hex'),slot:String(x.context.slot)}};
const wait=ms=>new Promise(r=>setTimeout(r,ms));
async function send(data,onSigned=()=>{}){
 let instruction={programAddress,accounts:[{address:signer.address,role:AccountRole.WRITABLE_SIGNER},{address:account,role:AccountRole.WRITABLE}],data};
 let {value:blockhash}=await rpc.getLatestBlockhash({commitment:'confirmed'}).send();
 let msg=pipe(createTransactionMessage({version:0}),m=>setTransactionMessageFeePayerSigner(signer,m),m=>appendTransactionMessageInstructions([instruction],m),m=>setTransactionMessageLifetimeUsingBlockhash(blockhash,m));
 let signed=await signTransactionMessageWithSigners(msg), wire=getBase64EncodedWireTransaction(signed), size=Buffer.from(wire,'base64').length;if(size>1232)throw Error(`Transaction too large: ${size}`);
 let signature=getSignatureFromTransaction(signed);onSigned(signature);let submitted=await rpc.sendTransaction(wire,{encoding:'base64',preflightCommitment:'confirmed'}).send();if(submitted!==signature)throw Error('RPC returned unexpected signature');append('attempts.jsonl',{time:new Date().toISOString(),signature,operation:data[0],wire_bytes:size});
 for(let i=0;i<60;i++){let r=await rpc.getSignatureStatuses([signature],{searchTransactionHistory:true}).send(),s=r.value[0];if(s?.err)throw Error(`Transaction failed ${signature}: ${JSON.stringify(s.err)}`);if(s?.confirmationStatus==='finalized')return {signature,slot:String(s.slot),wire_bytes:size};await wait(2000)}
 throw Error(`Confirmation timeout ${signature}; state will be reconciled before retry`);
}
function snapshot(){let p=spawnSync('python3',['-c',"import json,sys; from snapshot import read_snapshot; from codec import encode; s,a=read_snapshot(include_source=True); print(json.dumps({'snapshot':s,'source':a,'payload':encode(s).hex()},allow_nan=False))"],{cwd:root,encoding:'utf8',timeout:10000,maxBuffer:100000});if(p.status!==0)throw Error('Snapshot failed: '+p.stderr);return JSON.parse(p.stdout)}
function seqBytes(seq){let b=Buffer.alloc(8);b.writeBigUInt64LE(BigInt(seq));return b}
async function once(){
 let state=await getState(), pending=readPending();
 if(pending&&!pending.done&&state.seq===BigInt(pending.sequence)&&state.hash===pending.hash){
  // RPC context slot is not the publication slot. Associate a signature only after
  // its own status is finalized; a missing signature remains explicitly unknown.
  let commit=null;
  for(const signature of pending.commit_signatures||[]){const result=await rpc.getSignatureStatuses([signature],{searchTransactionHistory:true}).send();const status=result.value[0];if(status&&!status.err&&status.confirmationStatus==='finalized'){commit={signature,slot:String(status.slot)};break;}}
  append('receipts.jsonl',{sequence:pending.sequence,hash:pending.hash,account,commit,recovered:true});
  append('history.jsonl',{sequence:pending.sequence,hash:pending.hash,snapshot:pending.snapshot,source:pending.source,commit_signature:commit?.signature||null,finalized_slot:commit?.slot||null,recovered:true});writeDurable(pendingPath,{done:true});pending=null;
 }
 if(pending?.done)pending=null;
 if(pending&&BigInt(pending.sequence)!==state.seq+1n)throw Error('Pending sequence conflicts with finalized state; manual reconciliation required');
 if(pending&&BigInt(pending.snapshot.source_timestamp_ms)<=state.source){append('errors.jsonl',{time:new Date().toISOString(),error:'Pending observation is not newer than committed snapshot',sequence:pending.sequence});writeDurable(pendingPath,{done:true});pending=null;}
 if(!pending){let {snapshot:s,source,payload}=snapshot(),bytes=Buffer.from(payload,'hex');if(BigInt(s.source_timestamp_ms)<=state.source)throw Error('No newer source observation available');pending={sequence:String(state.seq+1n),hash:createHash('sha256').update(bytes).digest('hex'),payload,snapshot:s,source,receipt:{}};writeDurable(pendingPath,pending)}
 if(BigInt(pending.sequence)!==state.seq+1n)throw Error('Pending sequence conflicts with finalized state; manual reconciliation required');
 let seq=seqBytes(pending.sequence), payload=Buffer.from(pending.payload,'hex');
 let begin=await send(Buffer.concat([Buffer.from([1]),seq,Buffer.from(pending.hash,'hex')]));
 let chunks=[];for(let off=0;off<payload.length;off+=700){let offset=Buffer.alloc(4);offset.writeUInt32LE(off);chunks.push(await send(Buffer.concat([Buffer.from([2]),seq,offset,payload.subarray(off,off+700)])))}
 let commit=await send(Buffer.concat([Buffer.from([3]),seq]),signature=>{pending.commit_signatures=[...(pending.commit_signatures||[]),signature];writeDurable(pendingPath,pending)});state=await getState();if(state.seq!==BigInt(pending.sequence)||state.hash!==pending.hash)throw Error('Finalized state mismatch');
 append('receipts.jsonl',{time:new Date().toISOString(),sequence:pending.sequence,hash:pending.hash,account,begin,chunks,commit,slot:state.slot});
 append('history.jsonl',{sequence:pending.sequence,hash:pending.hash,snapshot:pending.snapshot,source:pending.source,commit_signature:commit.signature,finalized_slot:commit.slot});
 writeDurable(pendingPath,{done:true});console.log(`finalized sequence=${pending.sequence} signature=${commit.signature} slot=${commit.slot}`);
}
const interval=Number(process.env.RESEARCH_INTERVAL_SECONDS||300);if(!Number.isInteger(interval)||interval<60)throw Error('Interval must be at least 60 seconds');
let backoff=5000;do {try{await once();backoff=5000;if(process.argv.includes('--once'))break;await wait(interval*1000)}catch(e){console.error(new Date().toISOString(),e.message);append('errors.jsonl',{time:new Date().toISOString(),error:e.message});if(process.argv.includes('--once'))process.exitCode=1;else {await wait(backoff);backoff=Math.min(backoff*2,300000)}}}while(!process.argv.includes('--once'));
