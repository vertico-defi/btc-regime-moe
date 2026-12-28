#![allow(unexpected_cfgs)]
//! Isolated candidate only. No deployment, network, key or live-account access.
//! A rejected commit returns Ok after recording a nonzero rejection code;
//! clients must inspect state and must never equate transaction success with a
//! committed snapshot. This is a new v2 layout, not a v1 upgrade.
use solana_program::{account_info::{next_account_info,AccountInfo},entrypoint,entrypoint::ProgramResult,hash::hash,msg,program::invoke_signed,program_error::ProgramError,pubkey::Pubkey,system_instruction,sysvar::{rent::Rent,Sysvar}};

const HEADER:usize=136;
const SIZE:usize=372;
const ACCOUNT_SIZE:usize=HEADER+SIZE*2;
const MAGIC:&[u8;8]=b"VRSNAP02";
const SEEDS:&[u8]=b"research-v2";
const REJECT:usize=128;
entrypoint!(process_instruction);
fn bad()->ProgramError{ProgramError::InvalidInstructionData}
fn u64le(b:&[u8])->u64{u64::from_le_bytes(b.try_into().unwrap())}
fn u32le(b:&[u8])->u32{u32::from_le_bytes(b.try_into().unwrap())}
fn i64le(b:&[u8])->i64{i64::from_le_bytes(b.try_into().unwrap())}

pub fn process_instruction(program_id:&Pubkey,accounts:&[AccountInfo],data:&[u8])->ProgramResult{
 let mut it=accounts.iter();let authority=next_account_info(&mut it)?;let state=next_account_info(&mut it)?;
 if !authority.is_signer{return Err(ProgramError::MissingRequiredSignature)}
 let (expected,bump)=Pubkey::find_program_address(&[SEEDS,authority.key.as_ref()],program_id);
 if state.key!=&expected || !state.is_writable{return Err(ProgramError::InvalidSeeds)}
 let op=*data.first().ok_or_else(bad)?;
 if op==0{
  if data.len()!=1 || state.owner!=&solana_program::system_program::id() || state.data_len()!=0{return Err(bad())}
  let system=next_account_info(&mut it)?;let rent=Rent::get()?.minimum_balance(ACCOUNT_SIZE);
  invoke_signed(&system_instruction::create_account(authority.key,state.key,rent,ACCOUNT_SIZE as u64,program_id),&[authority.clone(),state.clone(),system.clone()],&[&[SEEDS,authority.key.as_ref(),&[bump]]])?;
  let mut s=state.try_borrow_mut_data()?;s[..8].copy_from_slice(MAGIC);s[8..40].copy_from_slice(authority.key.as_ref());return Ok(())
 }
 if state.owner!=program_id{return Err(ProgramError::IncorrectProgramId)}
 let mut s=state.try_borrow_mut_data()?;
 if s.len()!=ACCOUNT_SIZE || &s[..8]!=MAGIC || &s[8..40]!=authority.key.as_ref() || s[129..136]!=[0;7]{return Err(ProgramError::InvalidAccountData)}
 match op{
  1=>{
   if data.len()!=41 || u64le(&s[80..88])!=0 || s[REJECT]!=0{return Err(bad())}
   let seq=u64le(&data[1..9]);if seq<=u64le(&s[40..48]){return Err(bad())}
   s[80..88].copy_from_slice(&data[1..9]);s[88..120].copy_from_slice(&data[9..41]);s[120..124].fill(0);
  },
  2=>{
   if data.len()<14 || s[REJECT]!=0{return Err(bad())}
   let seq=u64le(&data[1..9]);let offset=u32le(&data[9..13]) as usize;let chunk=&data[13..];let end=offset.checked_add(chunk.len()).ok_or_else(bad)?;
   if seq==0 || seq!=u64le(&s[80..88]) || offset!=u32le(&s[120..124]) as usize || end>SIZE{return Err(bad())}
   s[HEADER+SIZE+offset..HEADER+SIZE+end].copy_from_slice(chunk);s[120..124].copy_from_slice(&(end as u32).to_le_bytes());
  },
  3=>{
   if data.len()!=9 || s[REJECT]!=0 || u64le(&data[1..9])==0 || u64le(&data[1..9])!=u64le(&s[80..88]) || u64le(&s[80..88])<=u64le(&s[40..48]) || u32le(&s[120..124]) as usize!=SIZE{return Err(bad())}
   let staged=&s[HEADER+SIZE..HEADER+2*SIZE];
   let reason=if hash(staged).to_bytes()!=s[88..120]{1}else if !valid_snapshot(staged){2}else if u64le(&s[40..48])>0 && i64le(&staged[8..16])<=i64le(&s[HEADER+8..HEADER+16]){3}else{0};
   if reason!=0{s[REJECT]=reason;msg!("candidate v2 stage rejected, code {}",reason);return Ok(())}
   s.copy_within(HEADER+SIZE..HEADER+2*SIZE,HEADER);let seq=s[80..88].to_vec();let digest=s[88..120].to_vec();s[40..48].copy_from_slice(&seq);s[48..80].copy_from_slice(&digest);s[124..128].copy_from_slice(&(SIZE as u32).to_le_bytes());s[80..124].fill(0);s[REJECT]=0;
  },
  4=>{
   if data.len()!=9 || !(1..=3).contains(&s[REJECT]) || u64le(&data[1..9])==0 || u64le(&data[1..9])!=u64le(&s[80..88]){return Err(bad())}
   msg!("candidate v2 rejected stage aborted, code {}",s[REJECT]);s[80..124].fill(0);s[REJECT]=0;
  },
  _=>return Err(bad())
 }
 Ok(())
}
fn valid_snapshot(b:&[u8])->bool{
 if b.len()!=SIZE || b[0]!=2 || b[1]!=5 || b[2..8]!=[0;6]{return false}
 let source=i64le(&b[8..16]);let captured=i64le(&b[16..24]);let inference=i64le(&b[24..32]);
 if source<=0 || captured<source || inference<0 || inference>captured{return false}
 for i in 0..5{
  let row=&b[32+i*68..32+(i+1)*68];let last=i64le(&row[60..68]);
  if row[0]!=i as u8 || row[1]!=42 || ![0u8,1,255].contains(&row[2]) || row[3]>2 || i64le(&row[12..20])!=10_000_000_000 || i64le(&row[44..52])<0 || (row[3]!=2 && i64le(&row[4..12])==i64::MIN) || last<0 || last>captured{return false}
 }
 true
}

#[cfg(test)] mod tests{
 use super::*;
 fn snapshot(t:i64)->Vec<u8>{
  let mut b=vec![0;SIZE];b[0]=2;b[1]=5;b[8..16].copy_from_slice(&t.to_le_bytes());b[16..24].copy_from_slice(&(t+1).to_le_bytes());b[24..32].copy_from_slice(&t.to_le_bytes());
  for i in 0..5{let n=32+i*68;b[n]=i as u8;b[n+1]=42;b[n+4..n+12].copy_from_slice(&10_000_000_000i64.to_le_bytes());b[n+12..n+20].copy_from_slice(&10_000_000_000i64.to_le_bytes());b[n+60..n+68].copy_from_slice(&t.to_le_bytes());}b
 }
 fn begin(program:&Pubkey,a:&[AccountInfo],seq:u64,digest:[u8;32])->ProgramResult{let mut b=vec![1];b.extend_from_slice(&seq.to_le_bytes());b.extend_from_slice(&digest);process_instruction(program,a,&b)}
 fn chunk(program:&Pubkey,a:&[AccountInfo],seq:u64,offset:u32,bytes:&[u8])->ProgramResult{let mut b=vec![2];b.extend_from_slice(&seq.to_le_bytes());b.extend_from_slice(&offset.to_le_bytes());b.extend_from_slice(bytes);process_instruction(program,a,&b)}
 fn end(program:&Pubkey,a:&[AccountInfo],op:u8,seq:u64)->ProgramResult{let mut b=vec![op];b.extend_from_slice(&seq.to_le_bytes());process_instruction(program,a,&b)}
 #[test] fn validator_rejects_malformed_and_legacy(){let mut b=snapshot(1000);assert!(valid_snapshot(&b));b[0]=1;assert!(!valid_snapshot(&b));b=snapshot(1000);b[33]=43;assert!(!valid_snapshot(&b));b=snapshot(1000);b[32+60..32+68].copy_from_slice(&1002i64.to_le_bytes());assert!(!valid_snapshot(&b));}
 #[test] fn print_synthetic_wire_for_independent_codec_check(){let b=snapshot(1000);assert!(valid_snapshot(&b));let hex:String=b.iter().map(|x|format!("{:02x}",x)).collect();println!("V2_SYNTHETIC_WIRE={}",hex);}
 #[test] fn python_client_instructions_commit_synthetic_payload(){
  fn unhex(s:&str)->Vec<u8>{assert!(s.len()%2==0);(0..s.len()).step_by(2).map(|i|u8::from_str_radix(&s[i..i+2],16).unwrap()).collect()}
  let mut lines=include_str!("../tests/client_fixture.hex").lines();let payload=unhex(lines.next().unwrap().strip_prefix("payload=").unwrap());assert_eq!(payload,snapshot(1000));
  let program=Pubkey::new_unique();let publisher=Pubkey::new_unique();let(pda,_)=Pubkey::find_program_address(&[SEEDS,publisher.as_ref()],&program);let system=solana_program::system_program::id();
  let(mut lamports,mut authority_lamports)=(1,1);let mut authority_data=[];let mut raw=vec![0u8;ACCOUNT_SIZE];raw[..8].copy_from_slice(MAGIC);raw[8..40].copy_from_slice(publisher.as_ref());
  let authority=AccountInfo::new(&publisher,true,true,&mut authority_lamports,&mut authority_data,&system,false,0);let state=AccountInfo::new(&pda,false,true,&mut lamports,&mut raw,&program,false,0);let accounts=[authority,state.clone()];let mut count=0;
  for _ in 0..4{let instruction=unhex(lines.next().unwrap().strip_prefix("op=").unwrap());assert!(process_instruction(&program,&accounts,&instruction).is_ok());count+=1;}
  assert_eq!(count,4);{let s=state.try_borrow_data().unwrap();assert_eq!(u64le(&s[40..48]),1);assert_eq!(s[REJECT],0);assert_eq!(&s[HEADER..HEADER+SIZE],&payload);}
  let bad=snapshot(2000);assert!(begin(&program,&accounts,2,[7;32]).is_ok());assert!(chunk(&program,&accounts,2,0,&bad).is_ok());assert!(end(&program,&accounts,3,2).is_ok());{let s=state.try_borrow_data().unwrap();assert_eq!(s[REJECT],1);assert_eq!(&s[HEADER..HEADER+SIZE],&payload);}
  let abort=unhex(lines.next().unwrap().strip_prefix("abort=").unwrap());assert!(process_instruction(&program,&accounts,&abort).is_ok());assert!(lines.next().is_none());let s=state.try_borrow_data().unwrap();assert_eq!(s[REJECT],0);assert_eq!(u64le(&s[40..48]),1);assert_eq!(&s[HEADER..HEADER+SIZE],&payload);
 }
 #[test] fn rejected_stages_preserve_commit_and_recover_with_authority(){
  let program=Pubkey::new_unique();let publisher=Pubkey::new_unique();let (pda,_)=Pubkey::find_program_address(&[SEEDS,publisher.as_ref()],&program);let system=solana_program::system_program::id();
  let(mut lamports,mut authority_lamports)=(1,1);let mut authority_data=[];let mut raw=vec![0u8;ACCOUNT_SIZE];raw[..8].copy_from_slice(MAGIC);raw[8..40].copy_from_slice(publisher.as_ref());
  let a=AccountInfo::new(&publisher,true,true,&mut authority_lamports,&mut authority_data,&system,false,0);let state=AccountInfo::new(&pda,false,true,&mut lamports,&mut raw,&program,false,0);let accounts=[a.clone(),state.clone()];
  let one=snapshot(1000);assert!(begin(&program,&accounts,1,hash(&one).to_bytes()).is_ok());assert!(chunk(&program,&accounts,1,0,&one[..100]).is_ok());assert!(end(&program,&accounts,3,1).is_err());assert!(chunk(&program,&accounts,1,100,&one[100..]).is_ok());assert!(end(&program,&accounts,3,1).is_ok());
  let two=snapshot(2000);assert!(begin(&program,&accounts,2,[7;32]).is_ok());assert!(chunk(&program,&accounts,2,0,&two).is_ok());assert!(end(&program,&accounts,3,2).is_ok());
  {let s=state.try_borrow_data().unwrap();assert_eq!(s[REJECT],1);assert_eq!(&s[HEADER..HEADER+SIZE],&one);assert_eq!(u64le(&s[40..48]),1);}
  assert!(begin(&program,&accounts,3,hash(&two).to_bytes()).is_err());let mut denied_lamports=1;let mut denied_data=[];let denied=AccountInfo::new(&publisher,false,true,&mut denied_lamports,&mut denied_data,&system,false,0);assert_eq!(end(&program,&[denied,state.clone()],4,2),Err(ProgramError::MissingRequiredSignature));
  assert!(end(&program,&accounts,4,2).is_ok());assert!(begin(&program,&accounts,2,hash(&two).to_bytes()).is_ok());assert!(chunk(&program,&accounts,2,0,&two).is_ok());assert!(end(&program,&accounts,3,2).is_ok());
  assert!(begin(&program,&accounts,3,hash(&two).to_bytes()).is_ok());assert!(chunk(&program,&accounts,3,0,&two).is_ok());assert!(end(&program,&accounts,3,3).is_ok());{let s=state.try_borrow_data().unwrap();assert_eq!(s[REJECT],3);assert_eq!(&s[HEADER..HEADER+SIZE],&two);assert_eq!(u64le(&s[40..48]),2);}
  assert!(end(&program,&accounts,4,3).is_ok());let mut invalid=snapshot(3000);invalid[0]=1;assert!(begin(&program,&accounts,3,hash(&invalid).to_bytes()).is_ok());assert!(chunk(&program,&accounts,3,0,&invalid).is_ok());assert!(end(&program,&accounts,3,3).is_ok());{let s=state.try_borrow_data().unwrap();assert_eq!(s[REJECT],2);assert_eq!(&s[HEADER..HEADER+SIZE],&two);}
  assert!(end(&program,&accounts,4,3).is_ok());let three=snapshot(3000);assert!(begin(&program,&accounts,3,hash(&three).to_bytes()).is_ok());assert!(chunk(&program,&accounts,3,0,&three).is_ok());assert!(end(&program,&accounts,3,3).is_ok());{let s=state.try_borrow_data().unwrap();assert_eq!(s[REJECT],0);assert_eq!(u64le(&s[40..48]),3);assert_eq!(&s[HEADER..HEADER+SIZE],&three);}
 }
}
