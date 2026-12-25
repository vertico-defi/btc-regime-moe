#![allow(unexpected_cfgs)]
use solana_program::{account_info::{next_account_info, AccountInfo}, entrypoint, entrypoint::ProgramResult, program::{invoke_signed}, program_error::ProgramError, pubkey::Pubkey, system_instruction, sysvar::{rent::Rent, Sysvar}, hash::hash};

// Header: magic(8), authority(32), committed sequence(8), committed hash(32),
// staging sequence(8), staging hash(32), staged length(4), committed length(4).
const HEADER: usize = 128;
const SIZE: usize = 1256;
const ACCOUNT_SIZE: usize = HEADER + SIZE * 2;
const MAGIC: &[u8;8] = b"VRSNAP01";
const SEEDS: &[u8] = b"research";
entrypoint!(process_instruction);
fn u64le(b: &[u8]) -> u64 { u64::from_le_bytes(b.try_into().unwrap()) }
fn u32le(b: &[u8]) -> u32 { u32::from_le_bytes(b.try_into().unwrap()) }
fn bad() -> ProgramError { ProgramError::InvalidInstructionData }

pub fn process_instruction(program_id: &Pubkey, accounts: &[AccountInfo], data: &[u8]) -> ProgramResult {
    let mut it = accounts.iter();
    let authority = next_account_info(&mut it)?;
    let state = next_account_info(&mut it)?;
    if !authority.is_signer { return Err(ProgramError::MissingRequiredSignature); }
    let (expected, bump) = Pubkey::find_program_address(&[SEEDS, authority.key.as_ref()], program_id);
    if state.key != &expected || !state.is_writable { return Err(ProgramError::InvalidSeeds); }
    let op = *data.first().ok_or_else(bad)?;
    if op == 0 {
        if data.len()!=1 || state.owner != &solana_program::system_program::id() || state.data_len()!=0 { return Err(bad()); }
        let system = next_account_info(&mut it)?;
        let rent = Rent::get()?.minimum_balance(ACCOUNT_SIZE);
        invoke_signed(&system_instruction::create_account(authority.key,state.key,rent,ACCOUNT_SIZE as u64,program_id), &[authority.clone(),state.clone(),system.clone()], &[&[SEEDS,authority.key.as_ref(),&[bump]]])?;
        let mut s=state.try_borrow_mut_data()?; s[..8].copy_from_slice(MAGIC); s[8..40].copy_from_slice(authority.key.as_ref());
        return Ok(());
    }
    if state.owner != program_id { return Err(ProgramError::IncorrectProgramId); }
    let mut s=state.try_borrow_mut_data()?;
    if s.len()!=ACCOUNT_SIZE || &s[..8]!=MAGIC || &s[8..40]!=authority.key.as_ref() { return Err(ProgramError::InvalidAccountData); }
    match op {
        // Begin replaces any incomplete stage but must strictly advance the committed sequence.
        1 => { if data.len()!=41 {return Err(bad())} let seq=u64le(&data[1..9]); if seq<=u64le(&s[40..48]) {return Err(bad())} s[80..88].copy_from_slice(&data[1..9]); s[88..120].copy_from_slice(&data[9..41]); s[120..124].fill(0); }
        // Contiguous chunks only: stale transactions cannot silently overwrite a stage.
        2 => { if data.len()<14 {return Err(bad())} let seq=u64le(&data[1..9]); let offset=u32le(&data[9..13]) as usize; let chunk=&data[13..]; if seq!=u64le(&s[80..88]) || offset!=u32le(&s[120..124]) as usize || offset+chunk.len()>SIZE {return Err(bad())} s[HEADER+SIZE+offset..HEADER+SIZE+offset+chunk.len()].copy_from_slice(chunk); s[120..124].copy_from_slice(&((offset+chunk.len()) as u32).to_le_bytes()); }
        3 => { if data.len()!=9 || u64le(&data[1..9])!=u64le(&s[80..88]) || u64le(&s[80..88])<=u64le(&s[40..48]) || u32le(&s[120..124]) as usize!=SIZE {return Err(bad())} let staged=&s[HEADER+SIZE..]; if hash(staged).to_bytes()!=s[88..120] || !valid_snapshot(staged) {return Err(bad())} if u64le(&s[40..48])>0 && i64::from_le_bytes(staged[8..16].try_into().unwrap()) <= i64::from_le_bytes(s[HEADER+8..HEADER+16].try_into().unwrap()) {return Err(bad())} s.copy_within(HEADER+SIZE..HEADER+SIZE*2, HEADER); let seq=s[80..88].to_vec(); let digest=s[88..120].to_vec(); s[40..48].copy_from_slice(&seq); s[48..80].copy_from_slice(&digest); s[124..128].copy_from_slice(&(SIZE as u32).to_le_bytes()); s[80..124].fill(0); }
        _ => return Err(bad()),
    }
    Ok(())
}
fn valid_snapshot(b: &[u8]) -> bool {
    if b.len()!=SIZE || b[0]!=1 || b[1]!=18 || b[2..8] != [0;6] { return false; }
    let source=i64::from_le_bytes(b[8..16].try_into().unwrap()); let captured=i64::from_le_bytes(b[16..24].try_into().unwrap()); let inference=i64::from_le_bytes(b[24..32].try_into().unwrap());
    if source<=0 || captured<source || inference>captured {return false;}
    for i in 0..18 { let row=&b[32+i*68..32+(i+1)*68]; if row[0] != (i/3) as u8 || row[1] != 42+(i%3) as u8 || ![0u8,1,255].contains(&row[2]) || row[3]>2 {return false;} let equity=i64::from_le_bytes(row[4..12].try_into().unwrap()); let initial=i64::from_le_bytes(row[12..20].try_into().unwrap()); let drawdown=i64::from_le_bytes(row[44..52].try_into().unwrap()); if initial<=0 || drawdown<0 || (row[3]!=2 && equity==i64::MIN) {return false;} }
    true
}
#[cfg(test)] mod tests {
 use super::*;
 #[test] fn rejects_bad_header() { assert!(!valid_snapshot(&vec![0;SIZE])); }
 #[test] fn staged_commit_authority_and_sequence() {
  let program=Pubkey::new_unique(); let publisher=Pubkey::new_unique(); let (pda,_)=Pubkey::find_program_address(&[SEEDS,publisher.as_ref()],&program);
  let mut lamports=1; let mut authority_lamports=1; let mut authority_data=[]; let system=solana_program::system_program::id();
  let mut raw=vec![0u8;ACCOUNT_SIZE]; raw[..8].copy_from_slice(MAGIC);raw[8..40].copy_from_slice(publisher.as_ref());
  let a=AccountInfo::new(&publisher,true,true,&mut authority_lamports,&mut authority_data,&system,false,0);
  let state=AccountInfo::new(&pda,false,true,&mut lamports,&mut raw,&program,false,0);
  let accounts=[a.clone(),state.clone()]; let mut snap=vec![0u8;SIZE]; snap[0]=1;snap[1]=18;snap[8..16].copy_from_slice(&1000i64.to_le_bytes());snap[16..24].copy_from_slice(&1001i64.to_le_bytes());snap[24..32].copy_from_slice(&999i64.to_le_bytes());
  for i in 0..18 { snap[32+i*68]=(i/3) as u8; snap[33+i*68]=42+(i%3) as u8; snap[44+i*68..52+i*68].copy_from_slice(&1000000i64.to_le_bytes()); }
  let mut begin=vec![1];begin.extend_from_slice(&1u64.to_le_bytes());begin.extend_from_slice(&hash(&snap).to_bytes());
  assert!(process_instruction(&program,&accounts,&begin).is_ok());
  let mut premature=vec![3];premature.extend_from_slice(&1u64.to_le_bytes());assert!(process_instruction(&program,&accounts,&premature).is_err());
  let mut chunk=vec![2];chunk.extend_from_slice(&1u64.to_le_bytes());chunk.extend_from_slice(&0u32.to_le_bytes());chunk.extend_from_slice(&snap);
  assert!(process_instruction(&program,&accounts,&chunk).is_ok());assert!(process_instruction(&program,&accounts,&chunk).is_err());
  let mut commit=vec![3];commit.extend_from_slice(&1u64.to_le_bytes());assert!(process_instruction(&program,&accounts,&commit).is_ok());assert!(process_instruction(&program,&accounts,&commit).is_err());assert!(process_instruction(&program,&accounts,&begin).is_err());
  let s=state.try_borrow_data().unwrap();assert_eq!(&s[HEADER..HEADER+SIZE],&snap);assert_eq!(u64le(&s[40..48]),1);drop(s);
  let mut bad_lamports=1;let mut bad_data=[];let bad=AccountInfo::new(&publisher,false,true,&mut bad_lamports,&mut bad_data,&system,false,0);assert_eq!(process_instruction(&program,&[bad,state.clone()],&begin),Err(ProgramError::MissingRequiredSignature)); let other=Pubkey::new_unique();let mut other_lamports=1;let mut other_data=[];let impostor=AccountInfo::new(&other,true,true,&mut other_lamports,&mut other_data,&system,false,0);assert_eq!(process_instruction(&program,&[impostor,state],&begin),Err(ProgramError::InvalidSeeds));
 }
}
