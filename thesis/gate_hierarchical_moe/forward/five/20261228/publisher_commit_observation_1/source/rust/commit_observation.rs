//! Local synthetic account-state fixtures; no deployment, keys, RPC or chain.
use research_snapshot::process_instruction;
use solana_program::{account_info::AccountInfo,hash::hash,pubkey::Pubkey};

const HEADER:usize=136;
const SIZE:usize=372;
fn snapshot(t:i64)->Vec<u8>{
 let mut b=vec![0;SIZE];b[0]=2;b[1]=5;b[8..16].copy_from_slice(&t.to_le_bytes());b[16..24].copy_from_slice(&(t+1).to_le_bytes());b[24..32].copy_from_slice(&t.to_le_bytes());
 for i in 0..5{let n=32+i*68;b[n]=i as u8;b[n+1]=42;b[n+4..n+12].copy_from_slice(&10_000_000_000i64.to_le_bytes());b[n+12..n+20].copy_from_slice(&10_000_000_000i64.to_le_bytes());b[n+60..n+68].copy_from_slice(&t.to_le_bytes());}b
}
fn emit(name:&str,data:&[u8]){let hex:String=data.iter().map(|b|format!("{:02x}",b)).collect();println!("{}={}",name,hex);}
fn begin(program:&Pubkey,a:&[AccountInfo],seq:u64,digest:[u8;32]){let mut b=vec![1];b.extend_from_slice(&seq.to_le_bytes());b.extend_from_slice(&digest);process_instruction(program,a,&b).unwrap();}
fn chunk(program:&Pubkey,a:&[AccountInfo],seq:u64,bytes:&[u8]){let mut b=vec![2];b.extend_from_slice(&seq.to_le_bytes());b.extend_from_slice(&0u32.to_le_bytes());b.extend_from_slice(bytes);process_instruction(program,a,&b).unwrap();}
fn end(program:&Pubkey,a:&[AccountInfo],op:u8,seq:u64){let mut b=vec![op];b.extend_from_slice(&seq.to_le_bytes());process_instruction(program,a,&b).unwrap();}

#[test]
fn emit_rejected_recovered_and_committed_fixture_states(){
 let program=Pubkey::new_unique();let publisher=Pubkey::new_from_array([b'a';32]);let(pda,_)=Pubkey::find_program_address(&[b"research-v2",publisher.as_ref()],&program);let system=solana_program::system_program::id();
 let(mut lamports,mut authority_lamports)=(1,1);let mut authority_data=[];let mut raw=vec![0u8;HEADER+2*SIZE];raw[..8].copy_from_slice(b"VRSNAP02");raw[8..40].copy_from_slice(publisher.as_ref());
 let authority=AccountInfo::new(&publisher,true,true,&mut authority_lamports,&mut authority_data,&system,false,0);let state=AccountInfo::new(&pda,false,true,&mut lamports,&mut raw,&program,false,0);let accounts=[authority,state.clone()];
 let old=snapshot(1000);begin(&program,&accounts,1,hash(&old).to_bytes());chunk(&program,&accounts,1,&old);end(&program,&accounts,3,1);{let s=state.try_borrow_data().unwrap();emit("OBS_BASELINE",&s);}
 let new=snapshot(2000);let mut damaged=new.clone();damaged[45]^=1;begin(&program,&accounts,2,hash(&new).to_bytes());chunk(&program,&accounts,2,&damaged);end(&program,&accounts,3,2);{let s=state.try_borrow_data().unwrap();assert_eq!(s[128],1);emit("OBS_REJECTED",&s);}
 end(&program,&accounts,4,2);{let s=state.try_borrow_data().unwrap();assert_eq!(s[128],0);emit("OBS_CLEARED",&s);}
 begin(&program,&accounts,2,hash(&new).to_bytes());chunk(&program,&accounts,2,&new);end(&program,&accounts,3,2);{let s=state.try_borrow_data().unwrap();assert_eq!(&s[HEADER..HEADER+SIZE],&new);emit("OBS_COMMITTED",&s);}
 emit("OBS_EXPECTED",&new);
}
