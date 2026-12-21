import { createPirClient } from "./pir_transport.js";
const $=id=>document.getElementById(id);
class LRU {
  constructor(maxBytes){this.max=maxBytes;this.bytes=0;this.map=new Map()}
  get(k){if(!this.map.has(k))return null;const v=this.map.get(k);this.map.delete(k);this.map.set(k,v);return v}
  set(k,v){const size=v.byteLength;if(this.map.has(k)){this.bytes-=this.map.get(k).byteLength;this.map.delete(k)}if(size>this.max)return;while(this.bytes+size>this.max){const key=this.map.keys().next().value;this.bytes-=this.map.get(key).byteLength;this.map.delete(key)}this.map.set(k,v);this.bytes+=size}
}
const DNA={A:0,C:1,G:2,T:3};
function revcomp(x,n){let y=0n;for(let i=0;i<n;i++){y=(y<<2n)| (3n-(x&3n));x>>=2n}return y}
function canonical(s){let x=0n;for(const c of s){if(!(c in DNA))return null;x=(x<<2n)|BigInt(DNA[c])}const r=revcomp(x,s.length);return x<r?x:r}
function spacedMask(l,s){const p="1".repeat(l-2*s)+"01".repeat(s);let mask=0n;for(const c of p)mask=(mask<<2n)|(c==="1"?3n:0n);return mask}
function getMinimizers(seq,k,l,spaces){const mask=spacedMask(l,spaces),out=[];for(let i=0;i+k<=seq.length;i++){const km=seq.slice(i,i+k);if(!/^[ACGT]+$/.test(km))continue;let best=null;for(let j=0;j+l<=km.length;j++){const c=canonical(km.slice(j,j+l))&mask;if(best===null||c<best)best=c}if(best!==null&&(out.length===0||out.at(-1)!==best))out.push(best)}return out}
function bucketIndex(m,seed,n){let x=(m^BigInt(seed))&((1n<<64n)-1n);x^=x>>30n;x=(x*0xbf58476d1ce4e5b9n)&((1n<<64n)-1n);x^=x>>27n;x=(x*0x94d049bb133111ebn)&((1n<<64n)-1n);x^=x>>31n;return Number(x%BigInt(n))}
function parseFastq(text){const lines=text.replace(/\r/g,"").split("\n"),out=[];for(let i=0;i+3<lines.length;i+=4){if(!lines[i].startsWith("@"))continue;out.push({name:lines[i].slice(1),seq:lines[i+1].trim(),qual:lines[i+3].trim()})}return out}
function parseNodes(txt){const p=new Map();for(const line of txt.split("\n")){const a=line.split("|").map(x=>x.trim());if(a.length>=2&&a[0])p.set(Number(a[0]),Number(a[1]))}return p}
function classify(taxids,parents){const scores=new Map();for(const id of taxids){if(!id)continue;let x=id,seen=new Set();while(!seen.has(x)){seen.add(x);scores.set(x,(scores.get(x)||0)+1);const p=parents.get(x);if(p===undefined||p===x)break;x=p}}let best=1,bestScore=-1;for(const [id,s] of scores){if(s>bestScore||(s===bestScore&&depth(id,parents)>depth(best,parents))){best=id;bestScore=s}}return best}
function depth(id,p){let d=0,seen=new Set();while(p.has(id)&&p.get(id)!==id&&!seen.has(id)){seen.add(id);id=p.get(id);d++}return d}
async function main(){const server=$("server").value.replace(/\/$/,"");const file=$("fastq").files[0];if(!file){$("status").textContent="Choose a FASTQ file.";return}
$("status").textContent="Loading manifest and taxonomy…";const [mr,tr]=await Promise.all([fetch(server+"/manifest"),fetch(server+"/taxonomy")]);if(!mr.ok||!tr.ok)throw Error("Could not load server manifest/taxonomy");const m=await mr.json(),parents=parseNodes(await tr.text());
const pir=await createPirClient(server,m);const cache=new LRU(Number($("cache").value)*1024*1024),reads=parseFastq(await file.text());let totalHits=0,done=0;$("results").innerHTML="";
for(const read of reads){const mins=getMinimizers(read.seq,m.k,m.l,m.minimizer_spaces),taxids=[];let hits=0;
 for(const min of mins){const idx=bucketIndex(min,BigInt(m.seed),m.bucket_count);let raw=cache.get(idx);if(raw){hits++}else{raw=await pir.lookup(idx);cache.set(idx,raw)}
 const dv=new DataView(raw.buffer,raw.byteOffset,raw.byteLength);for(let off=0;off<raw.length;off+=16){const key=dv.getBigUint64(off,true);if((dv.getUint32(off+12,true)&1)!==0 && key===min){taxids.push(dv.getUint32(off+8,true));break}}
 }
 const taxid=classify(taxids,parents);const tr=document.createElement("tr");for(const v of [read.name,taxid,mins.length,hits]){const td=document.createElement("td");td.textContent=v;tr.append(td)}$("results").append(tr);totalHits+=hits;done++;$("status").textContent=`Processed ${done}/${reads.length} reads. Local cache hits: ${totalHits}. Requests are sequential.`
}
}
$("run").addEventListener("click",()=>main().catch(e=>$("status").textContent="Error: "+e.message));
