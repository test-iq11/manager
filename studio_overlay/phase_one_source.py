"""Phase-one control-site inventory and direct editor integration.
Scan original Dart constructor sites (not runtime record values). Preserve
callback expressions; only wrap supported widget positions. Existing explicitly
registered controls retain their IDs. Audit counts are not a completion claim.
"""
from pathlib import Path
import sys,re,json,hashlib,collections
root=Path(sys.argv[1]).resolve()
pending={}
def read(name):
    if name not in pending:pending[name]=(root/name).read_text(encoding='utf-8')
    return pending[name]
def rep(name,a,b):
    s=read(name)
    if s.count(a)!=1:raise SystemExit('Phase-one closure anchor: '+name+' / '+a[:120])
    pending[name]=s.replace(a,b,1)

# Separate destination from visual card validation. It is local-only because
# publicDocument already strips the complete elementAppearance map.
p='lib/appearance_design.dart'
rep(p,"import 'design_contract.dart';","import 'design_contract.dart';\nimport 'native_actions.dart';")
rep(p,"read({'home':{'card':e.value}});","final value=e.value;if(e.key.toString().startsWith('native/')&&value is Map&&value.containsKey('destination')){if(!NativeActions.targets.containsKey(value['destination']))throw const FormatException('وجهة عنصر غير مسجلة');final visual=clone(value)..remove('destination');read({'home':{'card':visual}});}else{read({'home':{'card':value}});}")

p='lib/native_preview/native_section.dart'
rep(p,"import '../appearance_design.dart';","import '../appearance_design.dart';\nimport '../native_actions.dart';\nimport 'native_site_catalog.dart';")
rep(p,"NativeElementController(widget.elementAppearance,onChanged:widget.onElementAppearanceChanged);","NativeElementController(widget.elementAppearance,onChanged:widget.onElementAppearanceChanged,routes:{for(final e in NativeActions.targets.entries)if(NativeActions.enabled(e.key,settingsFor(e.key.split('/').first)))e.key:e.value},onNavigate:openRoute);")
rep(p,"  Future<Widget> buildNative()async{","""  void openRoute(String id){
    if(!mounted)return;
    final (scope,tool)=NativeActions.parse(id);
    if(!NativeActions.enabled(id,settingsFor(scope)))return;
    Navigator.of(context).push(MaterialPageRoute<void>(builder:(_)=>NativeSectionPreview(scope:scope,settings:settingsFor(scope),sections:widget.sections,dark:widget.dark,repo:widget.repo,branch:widget.branch,toolId:tool,appearance:widget.appearance,sharedEditor:editor)));
  }
  Future<void> elementIndex()async{
    final entries=<String,NativeElement>{
      for(final site in nativeSiteCatalog.entries.where((e)=>e.key.startsWith('native/${widget.scope}/')))
        site.key:NativeElement(id:site.key,title:site.value,child:const SizedBox.shrink(),redirectable:nativeRedirectableSites.contains(site.key)),
      for(final element in editor.observed.where((e)=>e.id.startsWith('native/${widget.scope}/')))element.id:element,
    };
    var query='';
    final selected=await showDialog<NativeElement>(context:context,builder:(dialog)=>StatefulBuilder(builder:(context,refresh){
      final filtered=entries.values.where((e)=>'${e.title} ${e.id}'.toLowerCase().contains(query.toLowerCase())).toList();
      return AlertDialog(title:Text('فهرس عناصر القسم • ${entries.length}'),content:SizedBox(width:560,height:430,child:Column(children:[
        const Text('مواقع العناصر المسجلة في المصدر والعناصر التي ظهرت أثناء المعاينة. قد تتشارك الصفوف المتكررة معرّفاً واحداً.'),
        TextField(decoration:const InputDecoration(labelText:'البحث بالعنصر أو ملف المصدر',prefixIcon:Icon(Icons.search)),onChanged:(v)=>refresh(()=>query=v)),
        Expanded(child:ListView.builder(itemCount:filtered.length,itemBuilder:(c,i){final e=filtered[i];return ListTile(title:Text(e.title),subtitle:Text(e.id),trailing:Icon(editor.style(e.id).isEmpty?Icons.tune:Icons.check_circle_outline),onTap:()=>Navigator.pop(dialog,e));})),
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(dialog),child:const Text('إغلاق'))]);
    }));
    if(selected!=null&&mounted)await selected.edit(context,editor);
  }
  Future<Widget> buildNative()async{""")
rep(p,"actions:[if(editor.editable)AnimatedBuilder","actions:[if(editor.editable)IconButton(tooltip:'فهرس عناصر الشاشة الأصلية',onPressed:elementIndex,icon:const Icon(Icons.manage_search)),if(editor.editable)AnimatedBuilder")
rep(p,"body:Column(children:[AnimatedBuilder(animation:editor,builder:(context,_)=>editor.editing?","body:Column(children:[if(editor.editable)AnimatedBuilder(animation:editor,builder:(context,_)=>Material(color:Theme.of(context).colorScheme.surfaceContainerHigh,child:Row(children:[IconButton(tooltip:'تراجع عن تعديل العنصر',onPressed:editor.canUndo?()=>editor.history(false):null,icon:const Icon(Icons.undo)),IconButton(tooltip:'إعادة تعديل العنصر',onPressed:editor.canRedo?()=>editor.history(true):null,icon:const Icon(Icons.redo)),Expanded(child:Text(editor.editing?'تحرير العناصر الأصلية':'تشغيل الوظائف الأصلية',maxLines:1,overflow:TextOverflow.ellipsis))]))),AnimatedBuilder(animation:editor,builder:(context,_)=>editor.editing?")

# Lexical masking protects strings, interpolation, nested comments and Dart
# callbacks. Do not rewrite typed model/painting/engine constructors.
def mask(source):
    n=len(source);out=list(source)
    def blank(a,b):
        for k in range(a,b):
            if out[k]!='\n':out[k]=' '
    def comment(i):
        if source.startswith('//',i):
            j=source.find('\n',i)
            return n if j<0 else j
        j=i+2;depth=1
        while j<n and depth:
            if source.startswith('/*',j):depth+=1;j+=2
            elif source.startswith('*/',j):depth-=1;j+=2
            else:j+=1
        return j
    def string(i,raw=False):
        q=source[i];triple=source.startswith(q*3,i);end=q*(3 if triple else 1);j=i+len(end)
        while j<n:
            if source.startswith(end,j):return j+len(end)
            if not raw and source[j]=='\\':j+=2;continue
            if not raw and source.startswith('${',j):
                j+=2;depth=1
                while j<n and depth:
                    if source.startswith(('//','/*'),j):j=comment(j)
                    elif source[j] in "'\"":j=string(j)
                    elif source[j] in 'rR' and j+1<n and source[j+1] in "'\"":j=string(j+1,True)
                    elif source[j]=='{':depth+=1;j+=1
                    elif source[j]=='}':depth-=1;j+=1
                    else:j+=1
                continue
            j+=1
        raise ValueError('Unterminated Dart string')
    i=0
    while i<n:
        if source.startswith(('//','/*'),i):j=comment(i);blank(i,j);i=j
        elif source[i] in "'\"":j=string(i);blank(i,j);i=j
        elif source[i] in 'rR' and i+1<n and source[i+1] in "'\"":j=string(i+1,True);blank(i,j);i=j
        else:i+=1
    return ''.join(out)

types=('FilledButton','ElevatedButton','OutlinedButton','TextButton','IconButton','FloatingActionButton','TextField','TextFormField','DropdownButtonFormField','DropdownButton','SwitchListTile','CheckboxListTile','RadioListTile','Switch','Checkbox','Slider','RangeSlider','FilterChip','ChoiceChip','ActionChip','ListTile')
button_types={'FilledButton','ElevatedButton','OutlinedButton','TextButton','IconButton','FloatingActionButton','ListTile'}
longpress=button_types|{'FilterChip','ChoiceChip','ActionChip'}
rx=re.compile(r'(?<![\w.])(?P<const>const\s+)?(?P<kind>'+ '|'.join(types)+r')(?:(?:\.(?:icon|tonal|tonalIcon|filled|filledTonal|outlined|adaptive))|(?:\s*<[\w?, <>]+>))?\s*\(')
native_rx=re.compile(r'\bNativeElement\s*\(')
def close(masked,opening):
    depth=1
    for i in range(opening+1,len(masked)):
        if masked[i]=='(':depth+=1
        elif masked[i]==')':
            depth-=1
            if not depth:return i+1
    raise ValueError('Unbalanced constructor')
def scope_for(name):
    if '/asilati/' in name:return 'questions'
    if '/qawaemi/' in name:return 'lists'
    if '/khattati/' in name:return 'khattati'
    if '/sajli/' in name:return 'records'
    if '/library/' in name:return 'library'
    if '/bell' in name:return 'notifications'
    if name.endswith('schedule_lab.dart'):return 'schedule'
    if name.endswith('teacher_hub.dart'):return 'schoolTools'
def quote(s):
    # JSON double-quoted literals are also Dart literals; escape interpolation.
    return json.dumps(s,ensure_ascii=False).replace('$','\\$')
labels={'FilledButton':'زر رئيسي','ElevatedButton':'زر مرتفع','OutlinedButton':'زر بإطار','TextButton':'زر نصي','IconButton':'زر أيقونة','FloatingActionButton':'زر عائم','TextField':'حقل نص','TextFormField':'حقل نموذج','DropdownButtonFormField':'قائمة اختيار في نموذج','DropdownButton':'قائمة اختيار','SwitchListTile':'مفتاح اختيار','CheckboxListTile':'مربع اختيار','RadioListTile':'اختيار مفرد','Switch':'مفتاح','Checkbox':'مربع اختيار','Slider':'منزلق','RangeSlider':'منزلق نطاق','FilterChip':'مرشح','ChoiceChip':'اختيار','ActionChip':'إجراء','ListTile':'صف تفاعلي'}
site_catalog={};redirectable=[];report=[];scanned=0
roots=[root/'lib/native_preview',root/'preview_modules/sajli/lib',root/'preview_modules/library/lib/user']
for folder in roots:
    for path in sorted(folder.rglob('*.dart')):
        name=path.relative_to(root).as_posix();scope=scope_for(name)
        if not scope:continue
        source=read(name);scanned+=1
        if not rx.search(source):continue
        masked=mask(source)
        manual=[(m.start(),close(masked,m.end()-1)) for m in native_rx.finditer(masked)]
        matches=[(m,close(masked,m.end()-1)) for m in rx.finditer(masked)]
        changes=[];seen=collections.Counter();skipped=0
        for m,end in matches:
            start=m.start();kind=m.group('kind')
            # Preserve explicit manual wrappers, including nested role widgets.
            if any(a<=start<b for a,b in manual):skipped+=1;continue
            # Skip ListTile containers with separately interactive descendants.
            if kind=='ListTile' and any(start<other.start()<end for other,_ in matches):skipped+=1;continue
            expr=source[start:end]
            if kind=='ListTile' and not re.search(r'\bonTap\s*:',masked[start:end]):skipped+=1;continue
            key=hashlib.sha256((name+'\0'+re.sub(r'\s+','',expr)).encode()).hexdigest()[:16]
            seen[key]+=1
            site='native/'+scope+'/site/'+key+('/'+str(seen[key]) if seen[key]>1 else '')
            # Static label only; never capture interpolated values or names.
            literal=re.search(r"(?:tooltip|hintText|labelText)\s*:\s*(['\"])([^'\"\n$]{1,60})\1",expr)
            if not literal:literal=re.search(r"(?:label|title|child)\s*:\s*(?:const\s+)?Text\(\s*(['\"])([^'\"\n$]{1,60})\1",expr)
            title=(literal.group(2) if literal else labels[kind])+' · '+path.name+':'+str(source.count('\n',0,start)+1)
            site_catalog[site]=title
            if kind in button_types:redirectable.append(site)
            # Keep const contexts const. NativeElement has a const constructor.
            prefix=('const ' if m.group('const') else '')+'NativeElement(id:'+quote(site)+',title:'+quote(title)+',longPress:'+str(kind in longpress).lower()+',child:'
            changes.append((start,prefix));changes.append((end,')'))
        if not changes:continue
        for pos,fragment in sorted(changes,key=lambda x:x[0],reverse=True):source=source[:pos]+fragment+source[pos:]
        if "import 'package:madrasati_cards/native_element.dart';" not in source and not re.search(r'^\s*part of\b',source,re.M):
            anchor="import 'package:flutter/material.dart';"
            if source.count(anchor)!=1:raise SystemExit('Missing Material import '+name)
            source=source.replace(anchor,anchor+"\nimport 'package:madrasati_cards/native_element.dart';",1)
        pending[name]=source
        report.append({'source':name,'newSites':len(changes)//2,'explicitOrNestedSkipped':skipped})
# The source index is deterministic, generated from actual call sites.
catalog='// Generated source-site inventory; do not edit.\nconst nativeSiteCatalog=<String,String>{\n'+''.join('  '+quote(k)+':'+quote(v)+',\n' for k,v in sorted(site_catalog.items()))+'};\nconst nativeRedirectableSites=<String>{\n'+''.join('  '+quote(k)+',\n' for k in sorted(redirectable))+'};\n'
if len(site_catalog)<100:raise SystemExit('Unexpectedly small source control inventory')
pending['lib/native_preview/native_site_catalog.dart']=catalog
# No automatic release, no changes to live school databases.
for name,source in pending.items():(root/name).write_text(source,encoding='utf-8')
(root/'PHASE-ONE-SOURCE-INVENTORY.json').write_text(json.dumps({'scannedFiles':scanned,'registeredSites':len(site_catalog),'redirectableSites':len(redirectable),'files':report},ensure_ascii=False,indent=2),encoding='utf-8')
print('Phase-one source audit:',scanned,'files;',len(site_catalog),'additional control sites;',len(redirectable),'redirectable.')
