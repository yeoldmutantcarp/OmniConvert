(() => {
"use strict";
const $ = (s) => document.querySelector(s);
const groups = {
Images:"png jpg jpeg bmp gif webp avif heic heif tiff tif svg ico psd dds exr hdr raw dng nef cr2 cr3 arw orf rw2 raf pcx pgm ppm pbm jp2 apng jpe jfif dib cur psb tga sgi ras pnm pcd xbm xpm xwd j2k jpf jpx jpm jng mng 3fr mef iiq kdc dcr erf mrw sr2 srf x3f pef crw k25",
Audio:"mp3 wav flac aac m4a ogg opus wma aiff au caf amr ac3 dts ape wv mp2 mid midi voc aifc amb cdda gsm snd cvsd htk ircam nist paf pvf sd2 sln w64 wve",
Video:"mp4 mov mkv webm avi wmv flv 3gp 3g2 mpeg mpg m2ts ts vob ogv rm asf divx mxf dv hevc av1 swf ogm wtv mod tod m1v mpeg2 m2v mts f4v mpe rmvb xvid yuv",
Documents:"pdf txt rtf doc docx odt ott html htm xml ps eps tex md markdown djvu xps docm dot dotm dotx abw wpd wps xhtml mht mhtml org rst adoc asciidoc latex oxps",
Spreadsheets:"csv tsv xls xlsx ods ots numbers dbf dif xlsm xlsb xlt xltx xltm prn sylk slk fods gnumeric",
Presentations:"ppt pptx pptm pot potx pps ppsx odp otp key potm ppsm",
Ebooks:"epub mobi azw azw3 prc pdb fb2 lrf lit cbz cbr rb snb tcr cb7 kfx",
Archives:"zip 7z rar tar gz tgz bz2 xz zst cab iso arj lzh wim deb rpm dmg cpio jar tbz2 txz lzma lzo xpi zipx z taz",
Fonts:"ttf otf woff woff2 eot dfont pfa pfb cff pt3 t11 t42 sfd ufo afm",
"Vectors & CAD":"ai eps svg emf wmf cdr cgm dxf dwg stl obj fbx dae 3ds blend gltf glb ply step iges 3mf skp ifc ccx cdt dst exp pcs pes sk sk1 3dm sat sab ipt iam gcode nc sldprt sldasm x_t x_b 3dxml vrml wrl x3d",
"Data & code":"json jsonl ndjson xml yaml yml toml ini sql db sqlite parquet avro geojson kml shp proto bin dat log css js ts tsx jsx py java c cpp cs go rs php rb swift ps1 sh wasm sqlitedb db3 duckdb ipynb r rdata rds sas7bdat sav dta mat h5 hdf5 fits fit gpx pbf osm"
};
const quick={Images:"png jpg webp avif gif",Audio:"mp3 wav flac aac",Video:"mp4 mov mkv webm",Documents:"pdf docx odt txt",Spreadsheets:"xlsx xls csv",Presentations:"pptx ppt odp",Ebooks:"epub mobi azw3",Archives:"zip 7z tar gz",Fonts:"ttf otf woff","Vectors & CAD":"svg eps ai dxf","Data & code":"json csv xml yaml"};
const catalogue=[];
Object.keys(groups).forEach((g)=>groups[g].split(/\s+/).forEach((ext)=>catalogue.push({group:g,ext})));
const allExt=[...new Set(catalogue.map((x)=>x.ext))];
const imageExt=new Set(["png","jpg","jpeg","bmp","gif","webp","avif","svg"]);
const textExt=new Set(["txt","md","markdown","html","htm","json","jsonl","ndjson","csv","tsv","xml"]);
const imageTargets=new Set(["png","jpg","jpeg","webp"]);
const mime={txt:"text/plain;charset=utf-8",html:"text/html;charset=utf-8",htm:"text/html;charset=utf-8",json:"application/json;charset=utf-8",csv:"text/csv;charset=utf-8",tsv:"text/tab-separated-values;charset=utf-8",xml:"application/xml;charset=utf-8",png:"image/png",jpg:"image/jpeg",jpeg:"image/jpeg",webp:"image/webp",md:"text/markdown;charset=utf-8"};
let queue=[],target="pdf",category="All",busy=false,api=localStorage.getItem("omniconvert-api")||"",apiOnline=false;
function ext(name){const i=name.lastIndexOf(".");return i>0?name.slice(i+1).toLowerCase():"";}
function base(name){const i=name.lastIndexOf(".");return i>0?name.slice(0,i):name;}
function groupOf(e){return Object.keys(groups).find((g)=>groups[g].split(/\s+/).includes(e))||"Other";}
function defaultTarget(e){return ({Images:"png",Audio:"mp3",Video:"mp4",Documents:"pdf",Spreadsheets:"xlsx",Presentations:"pdf",Ebooks:"epub",Archives:"zip",Fonts:"woff2","Vectors & CAD":"svg","Data & code":"json"})[groupOf(e)]||"pdf";}
function esc(v){return String(v).replace(/[&<>"']/g,(c)=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));}
function size(n){if(n<1000)return n+" B";const u=["KB","MB","GB"];let i=-1;do{n/=1000;i++;}while(n>=1000&&i<2);return n.toFixed(1)+" "+u[i];}
function toast(t,type){const n=$("#toast");n.textContent=t;n.className="toast show "+(type||"info");clearTimeout(toast.timer);toast.timer=setTimeout(()=>n.classList.remove("show"),3500);}
function engineBadge(state,text){$("#apiBadge").className="api-badge "+state;$("#apiStateText").textContent=state==="online"?"Engine connected":state==="checking"?"Checking engine":"Browser mode";$("#engineDetail").textContent=text;}
function localSupports(from,to){if(from===to)return true;if(imageExt.has(from)&&imageTargets.has(to))return true;if(textExt.has(from)&&["txt","json","csv","tsv","xml","html"].includes(to))return true;return false;}
async function ping(url,activate){
 if(typeof activate==="undefined")activate=url===api;
 if(!url){if(activate){apiOnline=false;engineBadge("offline","Browser conversions ready. Advanced conversion server is not connected.");draw();}return null;}
 if(activate)engineBadge("checking","Checking conversion engine…");
 try{const controller=new AbortController();const timer=setTimeout(()=>controller.abort(),9000);const r=await fetch(url+"/api/health",{signal:controller.signal});clearTimeout(timer);if(!r.ok)throw Error("HTTP "+r.status);const data=await r.json();if(activate){apiOnline=true;engineBadge("online",(data.available_engine_count||0)+" engines detected.");draw();}return data;}
 catch(e){if(activate){apiOnline=false;engineBadge("offline","Server unavailable: "+e.message+". Browser conversions are still ready.");draw();}return null;}
}
function progress(done,total){$("#progress").style.width=(total?Math.round(done/total*100):0)+"%";$("#progressLabel").textContent=total?Math.round(done/total*100)+"% complete":"Waiting for files";}
function drawQuick(){const g=groupOf(queue.length?queue[0].ext:"pdf");$("#quickFormats").innerHTML=(quick[g]||quick.Documents).split(/\s+/).map((x)=>'<button class="format-chip '+(x===target?"selected":"")+'" data-quick="'+x+'">'+x.toUpperCase()+"</button>").join("");}
function draw(){
 const needsServer=queue.some((x)=>!localSupports(x.ext,target));
 const serverReady=Boolean(api&&apiOnline);
 const blocked=needsServer&&!serverReady;
 $("#fileCount").textContent=queue.length+(queue.length===1?" file":" files");
 $("#clear").disabled=!queue.length||busy;$("#addMore").disabled=busy;$("#convert").disabled=!queue.length||busy||blocked;
 $("#convert").textContent=busy?"Converting…":blocked?"Connect engine to convert":"Convert "+queue.length+(queue.length===1?" file":" files");
 $("#convertCaption").textContent=!queue.length?"Choose files to see which conversion engines are required.":blocked?"This format pair needs the advanced server. Connect it with the Engine button.":needsServer?"Advanced engine connected. Your files will be sent to that server for conversion.":"This selected conversion can run in your browser.";
 $("#targetLabel").textContent=target.toUpperCase();
 $("#targetDetail").textContent=!queue.length?"Choose a file to begin.":blocked?"The selected format needs the advanced conversion server.":queue.length+" file(s) will be converted to ."+target;
 drawQuick();
 if(!queue.length){$("#queue").innerHTML='<div class="empty-queue"><div class="empty-icon">▤</div><strong>Your files will appear here</strong><span>Add one or more files to start a conversion.</span></div>';return;}
 $("#queue").innerHTML=queue.map((x)=>{
  const action=x.url?'<a class="download-link" href="'+x.url+'" download="'+esc(x.outputName)+'">Download ↓</a>':'<button class="icon-button remove-button" data-remove="'+x.id+'" '+(busy?"disabled":"")+'>×</button>';
  return '<article class="file-row"><div class="file-type">'+esc(x.ext.toUpperCase().slice(0,5))+'</div><div class="file-info"><strong>'+esc(x.file.name)+'</strong><span>'+size(x.file.size)+" · "+esc(groupOf(x.ext))+'</span>'+(x.error?'<div class="file-error">'+esc(x.error)+"</div>":"")+'</div><span class="file-status '+x.status.toLowerCase()+'">'+x.status+'</span><span class="file-output">.'+target.toUpperCase()+"</span>"+action+"</article>";
 }).join("");
}
function add(list){let count=0;Array.from(list||[]).forEach((f)=>{const e=ext(f.name);if(!e)return;if(queue.some((x)=>x.file.name===f.name&&x.file.size===f.size&&x.file.lastModified===f.lastModified))return;queue.push({id:String(Date.now()+Math.random()),file:f,ext:e,status:"Ready",url:"",error:"",outputName:""});count++;});if(count&&queue.length===count)target=defaultTarget(queue[0].ext);toast(count?count+" file(s) added.":"Those files are duplicates or have no extension.",count?"success":"warning");draw();progress(0,0);}
function tabs(){const cats=["All",...Object.keys(groups)];$("#tabs").innerHTML=cats.map((x)=>'<button class="category-tab '+(category===x?"active":"")+'" data-category="'+esc(x)+'">'+esc(x)+"</button>").join("");}
function formats(){const term=$("#formatSearch").value.toLowerCase().trim();const found=catalogue.filter((x)=>(category==="All"||category===x.group)&&(!term||x.ext.includes(term)||x.group.toLowerCase().includes(term)));$("#formats").innerHTML=found.map((x)=>'<button class="format-option '+(target===x.ext?"selected":"")+'" data-format="'+x.ext+'"><strong>'+x.ext.toUpperCase()+'</strong><span>'+esc(x.group)+"</span></button>").join("")||'<div class="no-formats">No matching formats.</div>';$("#formatResultCount").textContent=found.length+" formats shown";}
function csvRows(text,sep){
 const rows=[];let row=[],value="",quoted=false;
 for(let i=0;i<text.length;i++){const c=text[i];if(quoted){if(c==='"'&&text[i+1]==='"'){value+='"';i++;}else if(c==='"')quoted=false;else value+=c;}else if(c==='"'&&!value)quoted=true;else if(c===sep){row.push(value);value="";}else if(c==="\n"||c==="\r"){if(c==="\r"&&text[i+1]==="\n")i++;row.push(value);if(row.some((v)=>v.length))rows.push(row);row=[];value="";}else value+=c;}
 row.push(value);if(row.some((v)=>v.length))rows.push(row);return rows;
}
function tableObjects(text,sep){const rows=csvRows(text.replace(/^\uFEFF/,""),sep);if(!rows.length)return [];const heads=rows[0].map((v,i)=>v.trim()||"column_"+(i+1));return rows.slice(1).map((r)=>{const o={};heads.forEach((h,i)=>o[h]=r[i]||"");return o;});}
function objectsTable(rows,sep){if(!Array.isArray(rows)||!rows.length||rows.some((x)=>!x||typeof x!=="object"||Array.isArray(x)))throw Error("JSON to CSV/TSV requires an array of objects.");const heads=[...new Set(rows.flatMap((x)=>Object.keys(x)))];const enc=(v)=>{const s=v==null?"":typeof v==="object"?JSON.stringify(v):String(v);return /["\r\n]/.test(s)||s.includes(sep)?'"'+s.replace(/"/g,'""')+'"':s;};return [heads.map(enc).join(sep),...rows.map((x)=>heads.map((h)=>enc(x[h])).join(sep))].join("\r\n");}
function xmlObject(node){const o={};Array.from(node.attributes||[]).forEach((a)=>o["@"+a.name]=a.value);const children=Array.from(node.children||[]);const txt=Array.from(node.childNodes||[]).filter((n)=>n.nodeType===3||n.nodeType===4).map((n)=>n.nodeValue).join("").trim();children.forEach((c)=>{const v=xmlObject(c);if(Object.prototype.hasOwnProperty.call(o,c.tagName)){if(!Array.isArray(o[c.tagName]))o[c.tagName]=[o[c.tagName]];o[c.tagName].push(v);}else o[c.tagName]=v;});if(txt){if(Object.keys(o).length)o["#text"]=txt;else return txt;}return o;}
function parseXml(text){const d=new DOMParser().parseFromString(text,"application/xml");if(d.querySelector("parsererror")||!d.documentElement)throw Error("Invalid XML file.");return {[d.documentElement.tagName]:xmlObject(d.documentElement)};}
function xmlEsc(x){return String(x).replace(/&/g,"&amp;").replace(/</g,"&lt;").replace(/>/g,"&gt;").replace(/"/g,"&quot;");}
function xmlTag(x){const t=String(x).replace(/[^A-Za-z0-9_.-]/g,"_");return /^[A-Za-z_]/.test(t)?t:"item_"+t;}
function toXml(name,v){const t=xmlTag(name);if(Array.isArray(v))return v.map((x)=>toXml(t,x)).join("");if(v&&typeof v==="object"){const a=Object.keys(v).filter((k)=>k[0]==="@").map((k)=>" "+xmlTag(k.slice(1))+'="'+xmlEsc(v[k])+'"').join("");const c=Object.keys(v).filter((k)=>k[0]!=="@"&&k!=="#text").map((k)=>toXml(k,v[k])).join("");return "<"+t+a+">"+(v["#text"]?xmlEsc(v["#text"]):"")+c+"</"+t+">";}return "<"+t+">"+xmlEsc(v==null?"":v)+"</"+t+">";}
function htmlText(t){const d=new DOMParser().parseFromString(t,"text/html");d.querySelectorAll("script,style,noscript").forEach((x)=>x.remove());return (d.body.textContent||"").replace(/\s+/g," ").trim();}
function structured(text,from){if(from==="json")return JSON.parse(text);if(from==="jsonl"||from==="ndjson")return text.split(/\r?\n/).filter((x)=>x.trim()).map((x)=>JSON.parse(x));if(from==="csv")return tableObjects(text,",");if(from==="tsv")return tableObjects(text,"\t");if(from==="xml")return parseXml(text);if(from==="html"||from==="htm")return htmlText(text);return text;}
function convertText(text,from,to){
 if(to==="txt"){if(from==="html"||from==="htm")return htmlText(text);if(from==="xml"){const d=new DOMParser().parseFromString(text,"application/xml");if(d.querySelector("parsererror"))throw Error("Invalid XML file.");return d.documentElement.textContent||"";}if(from==="json"||from==="jsonl"||from==="ndjson")return JSON.stringify(structured(text,from),null,2);return text;}
 if(to==="json")return JSON.stringify(structured(text,from),null,2);
 if(to==="csv"||to==="tsv")return objectsTable(structured(text,from),to==="csv"?",":"\t");
 if(to==="xml"){const value=structured(text,from);if(!value||typeof value!=="object")throw Error("XML output needs structured data.");const keys=Object.keys(value);return '<?xml version="1.0" encoding="UTF-8"?>'+(keys.length===1?toXml(keys[0],value[keys[0]]):toXml("root",value));}
 if(to==="html")return '<!doctype html><meta charset="utf-8"><pre>'+esc(text)+"</pre>";
 throw Error("This format pair needs the advanced conversion engine.");
}
function outputName(f,e){return f.name.slice(0,f.name.lastIndexOf("."))+"."+e;}
async function inBrowser(file,to){
 const from=ext(file.name);
 if(from===to)return {blob:new Blob([file],{type:file.type||mime[to]||"application/octet-stream"}),name:outputName(file,to)};
 if(imageExt.has(from)&&imageTargets.has(to)){let bitmap;try{bitmap=await createImageBitmap(file);}catch(_){throw Error("The browser could not read this image. Try PNG, JPEG or WebP.");}const canvas=document.createElement("canvas");canvas.width=bitmap.width;canvas.height=bitmap.height;const ctx=canvas.getContext("2d");if(!ctx){bitmap.close();throw Error("Image canvas unavailable.");}if(to==="jpg"||to==="jpeg"){ctx.fillStyle="#fff";ctx.fillRect(0,0,canvas.width,canvas.height);}ctx.drawImage(bitmap,0,0);bitmap.close();const blob=await new Promise((resolve,reject)=>canvas.toBlob((b)=>b?resolve(b):reject(Error("The browser could not encode that image.")),mime[to],.92));return {blob,name:outputName(file,to)};}
 if(textExt.has(from)&&["txt","json","csv","tsv","xml","html"].includes(to)){const result=convertText(await file.text(),from,to);return {blob:new Blob([result],{type:mime[to]||"text/plain;charset=utf-8"}),name:outputName(file,to)};}
 throw Error("This conversion needs the advanced engine. No conversion server is connected.");
}
async function onServer(file,to){
 if(!api)throw Error("This format pair needs the advanced conversion server, which is not connected.");
 const data=new FormData();data.append("file",file,file.name);data.append("target_format",to);let response;
 try{response=await fetch(api+"/api/convert",{method:"POST",body:data});}catch(_){throw Error("Could not contact the conversion server. Check its URL and availability.");}
 if(!response.ok){let detail="Conversion failed (HTTP "+response.status+").";try{const body=await response.json();if(body.detail)detail=String(body.detail);}catch(_){}throw Error(detail);}
 const blob=await response.blob();if(!blob.size)throw Error("The conversion server returned an empty file.");return {blob,name:outputName(file,to)};
}
async function processOne(item){item.status="Converting";item.error="";draw();try{let result;try{result=await inBrowser(item.file,target);}catch(e){if(!api)throw e;result=await onServer(item.file,target);}item.outputName=result.name;item.url=URL.createObjectURL(result.blob);item.status="Done";}catch(e){item.status="Error";item.error=e.message||"Unexpected conversion error.";}draw();}
async function convertAll(){if(busy||!queue.length)return;busy=true;queue.forEach((x)=>{if(x.url)URL.revokeObjectURL(x.url);x.url="";x.error="";x.status="Queued";});progress(0,queue.length);draw();let done=0;for(const item of queue){await processOne(item);done++;progress(done,queue.length);}const ok=queue.filter((x)=>x.status==="Done").length;const bad=queue.length-ok;busy=false;draw();notify(bad?ok+" converted; "+bad+" failed. Read the file errors.":ok+" file(s) converted successfully.",bad?"warning":"success");}
function clearQueue(){if(busy)return;queue.forEach((x)=>{if(x.url)URL.revokeObjectURL(x.url);});queue=[];draw();progress(0,0);}
function closeModal(){$("#modal").hidden=true;}
$("#fileInput").addEventListener("change",(e)=>{add(e.target.files);e.target.value="";});
$("#browse").addEventListener("click",()=>$("#fileInput").click());
$("#addMore").addEventListener("click",()=>$("#fileInput").click());
$("#clear").addEventListener("click",clearQueue);
$("#convert").addEventListener("click",convertAll);
$("#chooseFormat").addEventListener("click",()=>{category="All";$("#formatSearch").value="";tabs();formats();$("#formatPicker").hidden=false;});
$("#closePicker").addEventListener("click",()=>$("#formatPicker").hidden=true);
const drop=$("#dropZone");
["dragenter","dragover"].forEach((n)=>drop.addEventListener(n,(e)=>{e.preventDefault();drop.classList.add("drag-over");}));
["dragleave","drop"].forEach((n)=>drop.addEventListener(n,(e)=>{e.preventDefault();drop.classList.remove("drag-over");}));
drop.addEventListener("drop",(e)=>add(e.dataTransfer.files));
$("#queue").addEventListener("click",(e)=>{const b=e.target.closest("[data-remove]");if(!b||busy)return;const i=queue.findIndex((x)=>x.id===b.dataset.remove);if(i>=0){if(queue[i].url)URL.revokeObjectURL(queue[i].url);queue.splice(i,1);draw();progress(0,0);}});
$("#quickFormats").addEventListener("click",(e)=>{const b=e.target.closest("[data-quick]");if(b){target=b.dataset.quick;draw();}});
$("#tabs").addEventListener("click",(e)=>{const b=e.target.closest("[data-category]");if(b){category=b.dataset.category;tabs();formats();}});
$("#formats").addEventListener("click",(e)=>{const b=e.target.closest("[data-format]");if(b){target=b.dataset.format;$("#formatPicker").hidden=true;draw();}});
$("#formatSearch").addEventListener("input",formats);
$("#engineButton").addEventListener("click",()=>{$("#apiUrl").value=api;$("#engineStatus").textContent=api?"Saved URL: "+api:"No server URL saved.";$("#modal").hidden=false;});
$("#modalClose").addEventListener("click",closeModal);
$("#modalCancel").addEventListener("click",closeModal);
$("#modal").addEventListener("click",(e)=>{if(e.target===$("#modal"))closeModal();});
$("#testEngine").addEventListener("click",async()=>{const url=$("#apiUrl").value.trim().replace(/\/+$/,"");if(!/^https?:\/\//i.test(url)){$("#engineStatus").textContent="Enter a complete http:// or https:// URL.";$("#engineStatus").className="engine-status error";return;}$("#testEngine").disabled=true;const r=await ping(url,url===api);$("#engineStatus").textContent=r?"Connected. "+(r.available_engine_count||0)+" engine(s) detected.":"Connection failed. Check URL and CORS settings.";$("#engineStatus").className="engine-status "+(r?"success":"error");$("#testEngine").disabled=false;});
$("#saveEngine").addEventListener("click",async()=>{const url=$("#apiUrl").value.trim().replace(/\/+$/,"");if(url&&!/^https?:\/\//i.test(url)){$("#engineStatus").textContent="Enter a complete http:// or https:// URL.";$("#engineStatus").className="engine-status error";return;}api=url;if(api)localStorage.setItem("omniconvert-api",api);else localStorage.removeItem("omniconvert-api");const r=await ping(api,true);closeModal();toast(api?(r?"Conversion engine connected.":"URL saved, but the server did not respond."):"Advanced engine disconnected.",r?"success":"warning");});
$("#year").textContent=new Date().getFullYear();$("#formatTotal").textContent=allExt.length+"+";
tabs();formats();draw();progress(0,0);ping(api,true);
})();