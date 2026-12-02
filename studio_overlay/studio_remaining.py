from pathlib import Path
import sys,shutil,re
root=Path(sys.argv[1]).resolve()
overlay=Path(__file__).resolve().parent
pending={}
def rep(name,a,b):
    s=pending.get(name)
    if s is None:s=(root/name).read_text(encoding='utf-8')
    if s.count(a)==1:
        pending[name]=s.replace(a,b,1)
        return
    # Handle formatting-only variations in the repository's original archive.
    pattern=r'\s*'.join(re.escape(c) for c in a if not c.isspace())
    matches=list(re.finditer(pattern,s))
    if len(matches)==1:
        m=matches[0]
        pending[name]=s[:m.start()]+b+s[m.end():]
        return
    if s.count(b)==1:
        pending[name]=s
        return
    print('Relevant lines:',name,[line[:500] for line in s.splitlines() if ('s.keys.any' in line or 'c.keys.any' in line or 'm.keys.any' in line or 'RowWorkflow.run' in line)])
    raise AssertionError('Studio feature anchor: '+name+' / '+a[:100]+'; exact='+str(s.count(a))+'; normalized='+str(len(matches)))

p='lib/row_workflow.dart'
rep(p,"'multiply':'ضرب','divide':'قسمة','block':'منع الحفظ','notice':'رسالة',","'multiply':'ضرب','divide':'قسمة','percent':'نسبة مئوية','round':'تقريب','block':'منع الحفظ','notice':'رسالة',")
rep(p,"static const arithmetic = {'add','subtract','multiply','divide'};","static const arithmetic = {'add','subtract','multiply','divide','percent','round'};\n  static const events = {'save':'كل حفظ','create':'إضافة سجل','update':'تعديل سجل'};")
# Insert the new property into the original step allowlist without assuming
# any order of its existing properties.
src=pending[p]
m=re.search(r"s\.keys\.any\(\(k\)\s*=>\s*!\s*\[([^\]]+)\]",src)
assert m is not None and "'action'" in m.group(1) and "'conditions'" in m.group(1),'Original step property allowlist not found'
if "'event'" not in m.group(1):
    pending[p]=src[:m.end(1)]+",'event'"+src[m.end(1):]
rep(p,"final a=s['action'],cs=s['conditions'];","final a=s['action'],cs=s['conditions'];\n      if(s['event']!=null&&!events.containsKey(s['event']))fail('حدث غير مدعوم');")
rep(p,"'field','op','value'].contains(k)","'field','op','value','source'].contains(k)")
rep(p,"literal(f,m['value']);","if(m['source']!=null){if(fs[m['source']]?['type']!=f['type'])fail('مقارنة الحقول تتطلب النوع نفسه');}else{literal(f,m['value']);}")
rep(p,"if(f!['type']!='number' || fs[s['source']]?['type']!='number' || s.containsKey('value'))","if(a=='round'||f!['type']!='number' || fs[s['source']]?['type']!='number' || s.containsKey('value'))")
rep(p,"final v=literal(f!,s['value']);if(a=='divide'&&v==0)fail('القسمة على صفر');","""final v=literal(f!,s['value']);if(a=='divide'&&v==0)fail('القسمة على صفر');
        if(a=='round'&&(v is! num||v<0||v>4||v!=v.round()))fail('التقريب من صفر إلى أربع منازل');""")
rep(p,"final y=literal(fs[c['field']]!,c['value']);","final y=c['source']==null?literal(fs[c['field']]!,c['value']):values[c['source']];\n    if(empty(y))return false;")
rep(p,"static RowWorkflowResult run(Map page,Map<String,dynamic> original){","static RowWorkflowResult run(Map page,Map<String,dynamic> original,{String event='update'}){\n    if(!['create','update'].contains(event))fail('حدث غير صالح');")
rep(p,"index++;final cs=(s['conditions'] as List).cast<Map>();","index++;final trigger=s['event']??'save';if(trigger!='save'&&trigger!=event){trace.add('$index: تخطي الحدث');continue;}final cs=(s['conditions'] as List).cast<Map>();")
# The actual archive already supports operands from fields.
rep(p,"final x=values[target],y=s.containsKey('source') ? values[s['source']] : literal(f,s['value']);","final x=values[target],y=s.containsKey('source') ? values[s['source']] : literal(f,s['value']);")
rep(p,"'divide'=>(x as num)/(y as num),_=>fail('عملية غير مدعومة')","'divide'=>(x as num)/(y as num),'percent'=>(x as num)*(y as num)/100,'round'=>num.parse((x as num).toStringAsFixed((y as num).toInt())),_=>fail('عملية غير مدعومة')")
p='lib/advanced_forms_page.dart'
rep(p,"_AdvancedRow(page:p,initial:Map<String,dynamic>.from(row?['values'] as Map? ?? {}))","_AdvancedRow(page:p,initial:Map<String,dynamic>.from(row?['values'] as Map? ?? {}),event:row==null?'create':'update')")
rep(p,"const _AdvancedRow({required this.page,required this.initial});final Map<String,dynamic> page,initial;","const _AdvancedRow({required this.page,required this.initial,required this.event});final Map<String,dynamic> page,initial;final String event;")
rep(p,"RowWorkflow.run(widget.page,values);","RowWorkflow.run(widget.page,values,event:widget.event);")
p='lib/row_workflow_editor.dart'
rep(p,"    if(!widget.alternative)...[const Divider(),pick('طريقة تحقق الشروط'","    if(!widget.alternative)...[pick('حدث التشغيل',RowWorkflow.events,step['event']??'save',(v)=>step['event']=v),const Divider(),pick('طريقة تحقق الشروط'")
# Preserve existing field operands and otherwise action.
rep(p,"else if(RowWorkflow.arithmetic.contains(action))...[","else if(action=='round')text('عدد المنازل العشرية (٠–٤)',step,'value')else if(RowWorkflow.arithmetic.contains(action))...[")
rep(p,"else text('القيمة',step,'value')\n    ]else text('القيمة',step,'value')","else text(action=='percent'?'النسبة المئوية':'القيمة',step,'value')\n    ]else text('القيمة',step,'value')")
rep(p,"final inputs=<String,String>{};String result='';","final inputs=<String,String>{};String result='',event='update';")
rep(p,"RowWorkflow.run(widget.page,values);","RowWorkflow.run(widget.page,values,event:event);")
rep(p,"const Text('تجربة معزولة لا تحفظ أي سجل. الحقول التي لم تدخلها تبقى فارغة.'),","const Text('تجربة معزولة لا تحفظ أي سجل. الحقول التي لم تدخلها تبقى فارغة.'),DropdownButtonFormField<String>(initialValue:event,decoration:const InputDecoration(labelText:'حدث الاختبار'),items:const [DropdownMenuItem(value:'create',child:Text('إضافة')),DropdownMenuItem(value:'update',child:Text('تعديل'))],onChanged:(v){if(v!=null)setState(()=>event=v);}),")
p='lib/batch_records.dart'
rep(p,"import 'package:flutter/material.dart';","import 'package:flutter/material.dart';\nimport 'package:flutter/foundation.dart';\nimport 'package:file_picker/file_picker.dart';\nimport 'advanced_forms_export.dart';")
rep(p,"  void runQuery() {","""  Future<void> exportQuery(String type) async {
    final rows=queryRows;
    if(rows==null||rows.isEmpty)return;
    try{
      final page=AdvancedForms.copy(widget.page);
      page['rows']=rows;
      AdvancedForms.validatePage(page);
      final bytes=switch(type){
        'pdf'=>await AdvancedFormsExport.pdf(page),
        'docx'=>await compute(AdvancedFormsExport.word,page),
        'xlsx'=>await compute(AdvancedFormsExport.excel,page),
        _=>throw const FormatException('صيغة غير مدعومة'),
      };
      final path=await FilePicker.saveFile(fileName:'query-report.$type',bytes:bytes);
      if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(path==null?'أُلغي التصدير':'تم تصدير السجلات المطابقة فقط')));
    }catch(e){if(mounted)setState(()=>error='$e');}
  }
  void runQuery() {""")
rep(p,"appBar: AppBar(title: const Text('الاستعلام والتعديل الجماعي')),","appBar: AppBar(title: const Text('الاستعلام والتعديل الجماعي'),actions:[PopupMenuButton<String>(tooltip:'تصدير نتائج الاستعلام فقط',enabled:queryRows?.isNotEmpty==true,onSelected:exportQuery,itemBuilder:(_)=>const [PopupMenuItem(value:'pdf',child:Text('PDF')),PopupMenuItem(value:'docx',child:Text('Word')),PopupMenuItem(value:'xlsx',child:Text('Excel'))])]),")
# Add explicit native destinations for the teacher hub instead of forwarding
# unrelated tools to the same section landing screen.
p='lib/native_actions.dart'
rep(p,"  static const local = <String,String>{","""  static const aliases=<String,String>{
    'schoolTools/search':'records/search',
    'schoolTools/student':'records/0',
    'schoolTools/classroom':'records/classroom',
    'schoolTools/analytics':'records/4',
    'schoolTools/schedule':'schedule/7',
  };
  static String resolve(String id)=>aliases[id]??id;
  static const local = <String,String>{""")
rep(p,"'records/0':'سجلي — ملفات التلاميذ',","""'schoolTools/search':'مركز المعلم — البحث عن التلاميذ',
    'schoolTools/student':'مركز المعلم — ملفات التلاميذ',
    'schoolTools/classroom':'مركز المعلم — متابعة الصف',
    'schoolTools/analytics':'مركز المعلم — إحصاءات المدرسة',
    'schoolTools/schedule':'مركز المعلم — محرك جدولي',
    'records/search':'سجلي — البحث عن التلاميذ',
    'records/classroom':'سجلي — متابعة الصف',
    'records/0':'سجلي — ملفات التلاميذ',""")
rep(p,"'questions/importBook'=>'schoolImport'","'records/search'=>'0','records/classroom'=>'1','questions/importBook'=>'schoolImport'")
p='lib/native_preview/native_section.dart'
src=(root/p).read_text(encoding='utf-8')
start=src.index("  void go(String scope)")
end=src.index("\n",start)
line=src[start:end]
line=line.replace("void go(String scope)","void go(String scope,[String? tool])").replace("if(!mounted)return;","if(!mounted)return;if(tool!=null&&!NativeActions.enabled('$scope/$tool',settingsFor(scope)))return;").replace("scope:scope,settings:settingsFor(scope)","scope:scope,toolId:tool,settings:settingsFor(scope)")
assert "toolId:tool" in line and line!=src[start:end]
src=src[:start]+line+src[end:]
start=src.index("  Future<Widget> buildNative()async{")
end=src.index("\n  @override Widget build",start)
body=src[start:end]
body=body.replace("    final settings=widget.settings;","""    final requested=widget.toolId==null?null:'${widget.scope}/${widget.toolId}';
    final resolved=requested==null?null:NativeActions.resolve(requested);
    final scope=resolved==null?widget.scope:NativeActions.parse(resolved).$1;
    final tool=resolved==null?widget.toolId:NativeActions.parse(resolved).$2;
    final settings=scope==widget.scope?widget.settings:settingsFor(scope);
    if(resolved!=null&&resolved!=requested&&!NativeActions.enabled(resolved,settings))throw const FormatException('الوظيفة الأصلية مخفية أو غير متاحة');""")
head,tail=body.split("    final dark=widget.dark;",1)
tail=tail.replace("widget.toolId","tool").replace("widget.scope","scope")
tail=tail.replace("onSearch:()=>go('records'),onStudent:()=>go('records'),onClassroom:()=>go('records'),","onSearch:()=>go('records','search'),onStudent:()=>go('records','0'),onClassroom:()=>go('records','classroom'),")
tail=tail.replace("onAnalytics:()=>go('records')","onAnalytics:()=>go('records','4')")
assert "onSearch:()=>go('records','search')" in tail and "onClassroom:()=>go('records','classroom')" in tail and "onAnalytics:()=>go('records','4')" in tail
body=head+"    final dark=widget.dark;"+tail
src=src[:start]+body+src[end:]
pending[p]=src
rep(p,"title:Text(targetLabels[widget.scope]??widget.scope)","title:Text(NativeActions.targets['${widget.scope}/${widget.toolId}']??targetLabels[widget.scope]??widget.scope)")
p='preview_modules/sajli/lib/main.dart'
rep(p,"final tool=widget.previewTool;\n    if(tool!=null&&['pdf'","""final tool=widget.previewTool;
    if(tool=='classroom'&&controls.enabled('1')){page=1;_classDashboard=true;}
    if(tool=='search'&&controls.enabled('0')){
      page=0;
      WidgetsBinding.instance.addPostFrameCallback((_){
        final routeContext=_navigator.currentState?.overlay?.context;
        if(mounted&&routeContext!=null)_pickStudent(routeContext);
      });
    }
    if(tool!=null&&['pdf'""")
p='lib/native_preview/khattati/planner.dart'
rep(p,"    final tool=widget.initialTool;\n    tab=switch(tool)","    final tool=widget.initialTool;\n    dedicatedSearch=tool=='search';\n    tab=switch(tool)")
rep(p,"  bool browsingGrade = false;","  bool browsingGrade = false;\n  bool dedicatedSearch = false;")
src=pending[p]
start=src.index("  Widget gradeCards(BuildContext c)")
end=src.index("  Widget library(BuildContext c)",start)
body=src[start:end]
body=body.replace("head('الخطط اليومية'),","head(dedicatedSearch?'البحث في الخطط':'الخطط اليومية'),",1).replace("const Text('اختر الصف الدراسي'),","Text(dedicatedSearch?'ابحث في جميع الصفوف حسب قواعد البحث المحددة':'اختر الصف الدراسي'),",1).replace("if (query.isEmpty)\n        GridView(","if(dedicatedSearch&&query.isEmpty)const Padding(padding:EdgeInsets.all(24),child:Center(child:Text('أدخل كلمة للبحث في الخطط')))\n      else if (query.isEmpty)\n        GridView(",1)
assert "أدخل كلمة للبحث" in body
pending[p]=src[:start]+body+src[end:]
rep(p,"onDestinationSelected: (i) => setState(() => tab = i),","onDestinationSelected: (i) => setState(() {tab=i;dedicatedSearch=false;query='';}),")
p='lib/section_preview.dart'
rep(p,"onTap:widget.allowEditing?()=>editOneTool(id):NativeActions.enabled('$scope/$id',settings)?()=>openNative(id):null","onTap:ToolWorkbench.specialized(scope,id)&&widget.allowEditing?()=>editOneTool(id):NativeActions.enabled('$scope/$id',settings)?()=>openNative(id):widget.allowEditing?()=>editOneTool(id):null")

for name,s in pending.items():(root/name).write_text(s,encoding='utf-8')
shutil.copyfile(overlay/'test/studio_workflow_events_test.dart',root/'test/studio_workflow_events_test.dart')
print('Studio: field operands, event-specific saves and filtered reporting integrated.')
