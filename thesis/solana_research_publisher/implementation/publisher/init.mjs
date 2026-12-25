#!/usr/bin/env node
import {readFileSync} from 'node:fs';
import {AccountRole,address,appendTransactionMessageInstructions,createKeyPairSignerFromBytes,createSolanaRpc,createTransactionMessage,getBase64EncodedWireTransaction,getProgramDerivedAddress,getAddressEncoder,pipe,setTransactionMessageFeePayerSigner,setTransactionMessageLifetimeUsingBlockhash,signTransactionMessageWithSigners} from '@solana/kit';
if(!process.env.RESEARCH_KEYPAIR||!process.env.RESEARCH_PROGRAM)throw Error('Set RESEARCH_KEYPAIR and RESEARCH_PROGRAM');
const rpc=createSolanaRpc('https://api.devnet.solana.com');
if(await rpc.getGenesisHash().send()!=='EtWTRABZaYq6iMfeYKouRu166VU2xqa1wcaWoxPkrZBG')throw Error('Unexpected genesis hash');
const signer=await createKeyPairSignerFromBytes(Uint8Array.from(JSON.parse(readFileSync(process.env.RESEARCH_KEYPAIR,'utf8'))));const programAddress=address(process.env.RESEARCH_PROGRAM);
const [state]=await getProgramDerivedAddress({programAddress,seeds:[new TextEncoder().encode('research'),getAddressEncoder().encode(signer.address)]});
if((await rpc.getAccountInfo(state,{commitment:'finalized',encoding:'base64'}).send()).value)throw Error(`Account already exists: ${state}; verify its owner before use`);
const instruction={programAddress,accounts:[{address:signer.address,role:AccountRole.WRITABLE_SIGNER},{address:state,role:AccountRole.WRITABLE},{address:address('11111111111111111111111111111111'),role:AccountRole.READONLY}],data:new Uint8Array([0])};
const {value:blockhash}=await rpc.getLatestBlockhash().send();const msg=pipe(createTransactionMessage({version:0}),m=>setTransactionMessageFeePayerSigner(signer,m),m=>appendTransactionMessageInstructions([instruction],m),m=>setTransactionMessageLifetimeUsingBlockhash(blockhash,m));const signed=await signTransactionMessageWithSigners(msg),wire=getBase64EncodedWireTransaction(signed);if(Buffer.from(wire,'base64').length>1232)throw Error('Transaction too large');
const sig=await rpc.sendTransaction(wire,{encoding:'base64',preflightCommitment:'confirmed'}).send();console.log(JSON.stringify({publisher:signer.address,account:state,signature:sig,network:'devnet'}));
