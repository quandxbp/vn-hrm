import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
import vm from 'node:vm';

const source=readFileSync(new URL('../../custom-addons/edu_gvnn/static/src/fields/session_video_links.js',import.meta.url),'utf8')
    .replace(/^import .*;\s*$/gm,'').replaceAll('export class ','class ');
const ctx=vm.createContext({Component:class{constructor(props){this.props=props;}},
    X2ManyField:class{},useState:x=>x,Dialog:class{},UrlField:class{},CopyButton:class{},URL,
    x2ManyField:{},registry:{category:()=>({add(){}})}});
vm.runInContext(source+'\nglobalThis.Editor=SessionVideoLinkEditor;',ctx);
let updates=[],closed=0;
const part={resId:22,id:'part22',data:{number:2,google_drive_url:'https://drive.google.com/file/d/old2/view',youtube_url:'https://youtu.be/old2'}};
const record={data:{paid:false,week_locked:false,google_drive_url:'https://drive.google.com/file/d/old1/view',
    youtube_url:'https://youtu.be/old1',recording_part_ids:{records:[part]}},
    async update(values,options){updates.push(JSON.parse(JSON.stringify({values,options})));return true;}};
const editor=(field='google_drive_url')=>{const e=new ctx.Editor({record,linkField:field,canAdd:field==='google_drive_url',close:()=>closed++});e.setup();return e;};
let e=editor();e.state.rows[0].value='https://drive.google.com/file/d/new1/view';e.addPart();
assert.equal(updates.length,0);e.props.close();assert.equal(updates.length,0,'Cancel never writes drafts');
e=editor();e.state.rows[0].value=' https://drive.google.com/file/d/new1/view ';e.state.rows[1].value='https://docs.google.com/file/d/new2/view';e.addPart();e.state.rows[2].value='https://drive.google.com/file/d/new3/view';await e.apply();
assert.deepEqual(updates[0],{values:{google_drive_url:'https://drive.google.com/file/d/new1/view',recording_part_ids:[
    [1,22,{google_drive_url:'https://docs.google.com/file/d/new2/view'}],[0,0,{number:3,google_drive_url:'https://drive.google.com/file/d/new3/view'}]]},options:{save:true}},'One atomic parent save, only selected link type');
const before=updates.length;e=editor();e.state.rows[0].value='https://drive.google.com/file/d/new/view';e.state.rows[1].value='javascript:alert(1)';await e.apply();assert.ok(e.state.error);assert.equal(updates.length,before,'Validate all parts before writing anything');
for(const flag of ['paid','week_locked']){record.data[flag]=true;e=editor();e.state.rows[0].value='https://drive.google.com/file/d/new/view';await e.apply();assert.ok(e.state.error);assert.equal(updates.length,before);record.data[flag]=false;}
for(const bad of ['https://drive.google.com.evil.test/file','https://user:pass@drive.google.com/file','https://drive.google.com:8443/file','ftp://drive.google.com/file']){e=editor();e.state.rows[0].value=bad;await e.apply();assert.ok(e.state.error);assert.equal(updates.length,before);}
e=editor('youtube_url');e.state.rows[0].value='https://www.youtube.com/watch?v=new1';e.state.rows[1].value='';await e.apply();assert.deepEqual(updates.at(-1).values,{youtube_url:'https://www.youtube.com/watch?v=new1',recording_part_ids:[[1,22,{youtube_url:false}]]});
e=editor('youtube_url');e.addPart();assert.equal(e.state.rows.length,2,'YouTube edits existing parts only');
e=editor();e.addPart();const row=e.state.rows.at(-1);e.removeDraft(row);assert.equal(e.state.rows.length,2);e.removeDraft(e.state.rows[1]);assert.equal(e.state.rows.length,2,'Never delete existing parts from the editor');
e=editor();e.state.rows[0].value='';await e.apply();assert.ok(e.state.error,'Drive part 1 required before additional Drive parts');
e=editor();const untouched=closed;await e.apply();assert.equal(closed,untouched+1);const count=updates.length;
record.update=async()=>false;e=editor();e.state.rows[0].value='https://drive.google.com/file/d/new/view';await e.apply();assert.ok(e.state.error);assert.equal(e.state.saving,false);
record.update=async()=>{throw Error('network');};e=editor();e.state.rows[0].value='https://drive.google.com/file/d/new/view';const beforeClose=closed;await e.apply();assert.ok(e.state.error);assert.equal(closed,beforeClose);assert.equal(updates.length,count);
console.log('PASS: drafts/cancel, atomic multi-part save, URL validation, independent columns, locks, additions, removals, unchanged and failed saves');
