// Paste-handler logic test using mocked browser primitives, not a real clipboard.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');

const html = fs.readFileSync(path.join(__dirname, '../src/mannfl_ai/web/index.html'), 'utf8');
const body = html.split('let imageRevision=0')[1].split('\nfunction showMix(')[0];
const classes = new Set(['hidden']);
const input = { value:'hello', selectionStart:5, selectionEnd:5,
  setRangeText(text,start,end) { this.value=this.value.slice(0,start)+text+this.value.slice(end); },
  dispatchEvent() {}, addEventListener(name, fn) { this[name]=fn; } };
const els = {question:input, 'paste-chip':{classList:{add:x=>classes.add(x), remove:x=>classes.delete(x)}},
  'paste-preview':{removeAttribute(){this.src='';}}, 'remove-image':{}, error:{textContent:''}};
const dimensions=[];
const context = {
  $: id => els[id], tags:()=>{}, error:e=>{els.error.textContent=e.message||String(e)},
  pendingImage:null, busy:false,
  document:{createElement:()=>{const c={getContext:()=>({fillRect(){},drawImage(){}}),
    toBlob(cb,type){dimensions.push([this.width,this.height,type]); cb({size:10});}};return c;}},
  URL:{createObjectURL:()=> 'blob:test', revokeObjectURL:()=>{}},
  Image:class {constructor(){this.naturalWidth=4000;this.naturalHeight=2000;}set src(value){queueMicrotask(()=>this.onload());}},
  FileReader:class {readAsDataURL(){this.result='data:image/jpeg;base64,/9j/';queueMicrotask(()=>this.onload());}},
  Event:class {}, queueMicrotask,
};
vm.createContext(context);
vm.runInContext('let imageRevision=0'+body,context);
async function main(){
  let cancelled=false;
  await input.paste({clipboardData:{items:[],getData:()=> ' text'},preventDefault:()=>{cancelled=true;}});
  assert.equal(cancelled,false);assert.equal(input.value,'hello');
  await input.paste({clipboardData:{items:[{kind:'file',type:'image/png',getAsFile:()=>({size:1024})}],getData:()=> ' text'},preventDefault:()=>{cancelled=true;}});
  assert.equal(cancelled,true);assert.equal(input.value,'hello text');assert.equal(context.pendingImage.mime_type,'image/jpeg');assert.equal(context.pendingImage.data,'/9j/');
  assert.equal(classes.has('hidden'),false);assert.deepEqual(dimensions[0],[1920,960,'image/jpeg']);
  els['remove-image'].onclick();assert.equal(context.pendingImage,null);assert.equal(classes.has('hidden'),true);
  await input.paste({clipboardData:{items:[{kind:'file',type:'image/png',getAsFile:()=>({size:26*1024*1024})}],getData:()=>''},preventDefault(){}});
  assert.match(els.error.textContent,/too large/i);assert.equal(context.pendingImage,null);
  console.log('Clipboard paste handler tests passed with mocked browser APIs.');
}
main().catch(e=>{console.error(e);process.exitCode=1;});
