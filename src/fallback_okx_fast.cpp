// Strict 30-second samples from OKX public 400-level archive JSON lines.
#include <algorithm>
#include <cctype>
#include <cmath>
#include <cstdlib>
#include <iomanip>
#include <iostream>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
using Levels=std::map<double,double>;
struct Pair {double p,q;};
const char* findval(const std::string&s,const char* key){std::string k="\""+std::string(key)+"\"";auto i=s.find(k);if(i==std::string::npos)return nullptr;i=s.find(':',i+k.size());if(i==std::string::npos)throw std::runtime_error("missing colon");const char*p=s.c_str()+i+1;while(std::isspace((unsigned char)*p))++p;return p;}
double number(const char*&p){while(std::isspace((unsigned char)*p)||*p==','||*p=='[')++p;bool quoted=*p=='"';if(quoted)++p;char*e=nullptr;double x=std::strtod(p,&e);if(e==p||!std::isfinite(x))throw std::runtime_error("invalid numeric value");p=e;if(quoted){if(*p!='"')throw std::runtime_error("invalid quoted number");++p;}return x;}
long long integer(const char*p){if(!p)throw std::runtime_error("missing integer");if(*p=='"')++p;char*e=nullptr;auto n=std::strtoll(p,&e,10);if(e==p)throw std::runtime_error("invalid integer");return n;}
std::vector<Pair> parse_levels(const std::string&s,const char*name){const char*p=findval(s,name);if(!p||*p!='[')throw std::runtime_error("missing levels");++p;std::vector<Pair> v;while(true){while(std::isspace((unsigned char)*p)||*p==',')++p;if(*p==']')break;if(*p!='[')throw std::runtime_error("invalid level opening");++p;double price=number(p),qty=number(p);if(price<=0||qty<0)throw std::runtime_error("invalid price/quantity");while(*p&&*p!=']')++p;if(*p!=']')throw std::runtime_error("invalid level closing");++p;v.push_back({price,qty});}return v;}
int main(int argc,char**argv){try{
 if(argc!=2)throw std::runtime_error("expected UTC day start in ms");long long start=std::stoll(argv[1]),end=start+86400000LL,bound=start+30000,last=-1,previous=-1,lastseq=0;bool seeded=false,has_lastseq=false,gap=false;Levels bids,asks;long long messages=0,seqs=0,prevs=0,resets=0,valid=0,clock_failed=0,incomplete=0;std::cout<<std::setprecision(17);std::cout<<"t,ovalid,omid,ospread,oimb,oage,obook_us\n";
 auto sample=[&](long long t){bool ok=seeded&&last>=0&&t>last&&t-last<=30000&&bids.size()>=20&&asks.size()>=20&&!gap;double b=NAN,a=NAN,bq=NAN,aq=NAN;if(ok){auto bi=bids.rbegin();auto ai=asks.begin();b=bi->first;a=ai->first;bq=bi->second;aq=ai->second;ok=b<a&&b>0&&a>0&&bq>0&&aq>0;}if(ok)++valid;else if(last<0||t<=last||t-last>30000)++clock_failed;else ++incomplete;std::cout<<t*1000<<','<<(ok?"true":"false")<<','<<(b+a)/2<<','<<a-b<<','<<(bq-aq)/(bq+aq+1e-10)<<','<<(last>=0?double(t-last)/1000:NAN)<<','<<(last>=0?double(last)*1000:NAN)<<'\n';gap=false;};
 auto until=[&](long long t){while(bound<=end&&bound<=t){sample(bound);bound+=30000;}};std::string line;
 while(std::getline(std::cin,line)){++messages;const char*ip=findval(line,"instId");if(!ip||std::string(ip).find("\"BTC-USDT\"")!=0)throw std::runtime_error("unexpected instrument");auto ts=integer(findval(line,"ts"));if(ts<start||ts>=end||(previous>=0&&ts<previous))throw std::runtime_error("invalid or regressed OKX timestamp");const char*a=findval(line,"action");if(!a)throw std::runtime_error("missing action");bool snapshot=std::string(a).find("\"snapshot\"")==0,update=std::string(a).find("\"update\"")==0;if(!snapshot&&!update)throw std::runtime_error("unsupported action");const char*sp=findval(line,"seqId");const char*pp=findval(line,"prevSeqId");seqs+=sp!=nullptr;prevs+=pp!=nullptr;bool has_seq=sp!=nullptr;long long seq=has_seq?integer(sp):0;
  if(update&&seeded&&has_lastseq&&pp&&integer(pp)!=lastseq){long long reset=std::min(ts,previous+1);until(reset);bids.clear();asks.clear();seeded=false;last=-1;gap=true;++resets;}
  until(ts);auto bs=parse_levels(line,"bids"),as=parse_levels(line,"asks");if(snapshot){bids.clear();asks.clear();seeded=true;}if(seeded){for(auto x:bs){if(x.q==0)bids.erase(x.p);else bids[x.p]=x.q;}for(auto x:as){if(x.q==0)asks.erase(x.p);else asks[x.p]=x.q;}last=ts;}previous=ts;lastseq=seq;has_lastseq=has_seq;
 }
 if(!messages)throw std::runtime_error("empty archive");until(end);std::cerr<<"{\"messages\":"<<messages<<",\"sequence_ids\":"<<seqs<<",\"previous_sequence_ids\":"<<prevs<<",\"sequence_resets\":"<<resets<<",\"valid\":"<<valid<<",\"clock_failed\":"<<clock_failed<<",\"incomplete_or_crossed\":"<<incomplete<<",\"bars\":2880}"<<std::endl;return 0;
 }catch(const std::exception&e){std::cerr<<e.what()<<std::endl;return 1;}}
