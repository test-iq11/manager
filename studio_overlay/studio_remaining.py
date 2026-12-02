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


# Bounded nested AND/OR/NOT groups, with backwards-compatible leaf conditions.
p='lib/row_workflow.dart'
rep(p,"  static void validate(Map page){","""  static const maxConditionDepth=4, maxConditionNodes=40;
  static int validateConditions(List nodes,Map<String,Map> fs,[int depth=0]){
    if(depth>maxConditionDepth||nodes.length>maxConditions)fail('تجاوز حدود الشروط المتداخلة');
    var count=0;
    for(final raw in nodes){
      if(raw is! Map)fail('شرط غير صالح');
      final c=raw as Map;
      count++;
      if(c.containsKey('conditions')){
        if(c.keys.any((k)=>!['mode','conditions','negate'].contains(k))||
           !['all','any'].contains(c['mode'])||c['conditions'] is! List||
           (c['conditions'] as List).isEmpty||
           (c.containsKey('negate')&&c['negate'] is! bool))fail('مجموعة شروط غير صالحة');
        count+=validateConditions(c['conditions'] as List,fs,depth+1);
      }else{
        if(c.keys.any((k)=>!['field','op','value','source'].contains(k))||
          !fs.containsKey(c['field'])||!comparisons.containsKey(c['op']))fail('مرجع شرط غير صالح');
        final f=fs[c['field']]!,op=c['op'];
        if(['empty','present'].contains(op)){
          if(c.containsKey('source'))fail('شرط الفراغ لا يحتاج حقلاً للمقارنة');
        }else{
          if(['gt','ge','lt','le'].contains(op)&&f['type']!='number')fail('المقارنة العددية تحتاج حقلاً رقمياً');
          if(c.containsKey('source')){
            if(c.containsKey('value')||fs[c['source']]?['type']!=f['type'])fail('اختر حقلاً من النوع نفسه دون قيمة ثابتة');
          }else{literal(f,c['value']);}
        }
      }
      if(count>maxConditionNodes)fail('عدد الشروط المتداخلة يتجاوز الحد');
    }
    return count;
  }
  static void validate(Map page){""")
src=pending[p]
start=src.index("      for(final c in cs as List){")
end=src.index("      if(a=='notice'||a=='block'){",start)
pending[p]=src[:start]+"      validateConditions(cs as List,fs);\n"+src[end:]
rep(p,"    final x=values[c['field']],op=c['op'];","""    if(c.containsKey('conditions')){
      final children=(c['conditions'] as List).cast<Map>();
      final match=c['mode']=='all'?children.every((n)=>matches(n,values,fs)):children.any((n)=>matches(n,values,fs));
      return c['negate']==true?!match:match;
    }
    final x=values[c['field']],op=c['op'];""")
p='lib/row_workflow_editor.dart'
rep(p,"  void save(){try{RowWorkflow.validate({'fields':widget.fields.values.toList(),RowWorkflow.key:[step]});","""  Map<String,dynamic> newLeaf()=>{'field':names.keys.first,'op':'eq','value':''};
  Map<String,dynamic> newGroup()=>{'mode':'all','conditions':<dynamic>[newLeaf()],'negate':false};
  Widget conditionButtons(List<Map> items,int depth)=>Wrap(spacing:8,runSpacing:4,children:[
    OutlinedButton.icon(onPressed:items.length>=RowWorkflow.maxConditions||names.isEmpty?null:()=>setState(()=>items.add(newLeaf())),icon:const Icon(Icons.add),label:const Text('إضافة شرط')),
    OutlinedButton.icon(onPressed:items.length>=RowWorkflow.maxConditions||names.isEmpty||depth>=RowWorkflow.maxConditionDepth?null:()=>setState(()=>items.add(newGroup())),icon:const Icon(Icons.account_tree_outlined),label:const Text('إضافة مجموعة')),
  ]);
  Widget conditionCard(Map c,List<Map> siblings,int depth){
    final group=c.containsKey('conditions');
    final children=group?(c['conditions'] as List).cast<Map>():<Map>[];
    final compatible={for(final e in widget.fields.entries)if(e.value['type']==widget.fields[c['field']]?['type'])e.key:names[e.key]!};
    return Card(key:ObjectKey(c),margin:const EdgeInsets.symmetric(vertical:5),child:Padding(padding:EdgeInsets.all(depth>1?6:12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      if(group)...[
        Text('مجموعة شروط — المستوى '+(depth+1).toString(),style:Theme.of(context).textTheme.titleSmall),
        pick('طريقة تحقق المجموعة',const {'all':'جميع الشروط (و)','any':'أي شرط (أو)'},c['mode'],(v)=>c['mode']=v),
        SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('عكس نتيجة المجموعة (ليس)'),value:c['negate']==true,onChanged:(v)=>setState(()=>c['negate']=v)),
        for(final child in children)conditionCard(child,children,depth+1),
        conditionButtons(children,depth+1),
      ]else...[
        pick('حقل الشرط',names,c['field'],(v){c['field']=v;c.remove('source');c['value']='';c['op']='eq';}),
        KeyedSubtree(key:ValueKey(c['field']),child:pick('المقارنة',RowWorkflow.comparisons,c['op'],(v){c['op']=v;if(['empty','present'].contains(v)){c.remove('source');c.remove('value');}else if(!c.containsKey('source')){c['value']??='';}})),
        if(!['empty','present'].contains(c['op']))...[
          pick('مصدر المقارنة',const {'constant':'قيمة ثابتة','field':'حقل آخر'},c.containsKey('source')?'field':'constant',(v){
            c.remove('source');c.remove('value');
            if(v=='field'){c['source']=compatible.keys.isEmpty?null:compatible.keys.first;}else{c['value']='';}
          }),
          if(c.containsKey('source'))KeyedSubtree(key:ValueKey('source '+c['field'].toString()),child:pick('حقل المقارنة',compatible,c['source'],(v)=>c['source']=v))
          else KeyedSubtree(key:ValueKey('value '+c['field'].toString()),child:text('قيمة الشرط',c,'value')),
        ],
      ],
      TextButton.icon(onPressed:()=>setState(()=>siblings.remove(c)),icon:const Icon(Icons.delete_outline),label:Text(group?'إزالة المجموعة':'إزالة الشرط')),
    ])));
  }
  void save(){try{RowWorkflow.validate({'fields':widget.fields.values.toList(),RowWorkflow.key:[step]});""")
src=pending[p]
start=src.index("    for(final c in conditions)Card(")
end=src.index("    if(conditions.isNotEmpty)OutlinedButton.icon(",start)
pending[p]=src[:start]+"    for(final c in conditions)conditionCard(c,conditions,0),\n    conditionButtons(conditions,0),\n"+src[end:]

for name,s in pending.items():(root/name).write_text(s,encoding='utf-8')
shutil.copyfile(overlay/'test/studio_workflow_events_test.dart',root/'test/studio_workflow_events_test.dart')
test_path=root/'test/studio_workflow_events_test.dart'
test_src=test_path.read_text(encoding='utf-8')
assert test_src.count('void main(){')==1
test_src=test_src.replace('void main(){','void main(){\n'+"\n  test('nested groups support AND OR NOT, field comparison and alternative',(){\n    final p=sample()..[RowWorkflow.key]=[\n      action('set',{'target':'result','value':'100','conditions':[\n        {'mode':'any','conditions':[{'field':'score','op':'gt','source':'weight'},{'field':'weight','op':'eq','value':'0'}]},\n        {'mode':'all','negate':true,'conditions':[{'field':'score','op':'lt','value':'0'}]},\n      ],'otherwise':action('set',{'target':'result','value':'1'})}),\n    ];\n    final yes=<String,dynamic>{'score':80,'weight':20,'result':0};\n    final no=<String,dynamic>{'score':-1,'weight':0,'result':0};\n    expect(RowWorkflow.run(p,yes).values['result'],100);\n    expect(RowWorkflow.run(p,no).values['result'],1);\n    expect(yes['result'],0);\n    final decoded=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));\n    expect((decoded['pages'] as List).single[RowWorkflow.key],p[RowWorkflow.key]);\n  });\n  test('invalid nested groups, excessive depth and conflicting operand rejected',(){\n    final p=sample();\n    void reject(Map c){\n      p[RowWorkflow.key]=[action('notice',{'message':'تنبيه','conditions':[c]})];\n      expect(()=>AdvancedForms.validatePage(p),throwsFormatException);\n    }\n    reject({'mode':'all','conditions':[]});\n    reject({'mode':'all','negate':'true','conditions':[{'field':'score','op':'eq','value':'0'}]});\n    reject({'field':'score','op':'gt','source':'weight','value':'0'});\n    Map node={'field':'score','op':'eq','value':'0'};\n    for(var i=0;i<RowWorkflow.maxConditionDepth+1;i++){node={'mode':'all','conditions':[node]};}\n    reject(node);\n  });\n",1)
test_path.write_text(test_src,encoding='utf-8')
print('Studio: field operands, event-specific saves and filtered reporting integrated.')


# Render the actual PDF from the current draft, with bounded asynchronous work.
# This is independent of the manual preview/export and never writes user data.
p=root/'lib/print_template_page.dart'
s=p.read_text(encoding='utf-8')
def print_rep(a,b):
    global s
    if s.count(a)!=1:raise AssertionError('Print live preview anchor: '+a[:100])
    s=s.replace(a,b,1)
print_rep("import 'workspace_intro.dart';","import 'workspace_intro.dart';\nimport 'dart:async';\nimport 'dart:typed_data';")
# All property changes, including text edits, refresh the same real exporter.
s=s.replace('setState(', '_edit(')
print_rep("  String error='';int revision=0;","""  String error='';int revision=0;
  bool live=false, rendering=false, queued=false;
  int generation=0, shownGeneration=0;
  Timer? debounce;
  Uint8List? liveBytes;
  String liveError='';
  void _edit(VoidCallback action){
    if(!mounted)return;
    setState(action);
    if(live)_schedule();
  }
  void _schedule(){
    generation++;
    debounce?.cancel();
    if(!live)return;
    debounce=Timer(const Duration(milliseconds:450),(){
      if(!mounted||!live)return;
      if(rendering){queued=true;return;}
      unawaited(_renderLive());
    });
  }
  Future<void> _renderLive()async{
    if(!mounted||!live||rendering)return;
    final stamp=generation;
    queued=false;
    setState((){rendering=true;liveError='';});
    try{
      final snapshot=AdvancedForms.copy({...p,'printTemplate':t});
      final bytes=await AdvancedFormsExport.pdf(snapshot);
      if(mounted&&live&&stamp==generation){
        setState((){liveBytes=bytes;shownGeneration=stamp;});
      }
    }catch(e){
      if(mounted&&live&&stamp==generation)setState((){liveError='$e';liveBytes=null;});
    }finally{
      if(mounted){
        setState(()=>rendering=false);
        if(live&&queued){queued=false;unawaited(_renderLive());}
      }
    }
  }
  void _toggleLive(bool enabled){
    debounce?.cancel();
    generation++;
    setState((){live=enabled;liveBytes=null;liveError='';queued=false;});
    if(enabled)_schedule();
  }
  @override void dispose(){debounce?.cancel();super.dispose();}
  Widget livePanel(){
    final bytes=liveBytes;
    return Card(child:Padding(padding:const EdgeInsets.all(8),child:Column(
      crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      SwitchListTile(title:const Text('معاينة PDF مباشرة'),subtitle:const Text('تعرض الملف الحقيقي بعد توقف التعديل لحظة؛ لا تحفظ السجلات.'),value:live,onChanged:_toggleLive),
      if(live)...[
        if(rendering||shownGeneration!=generation&&liveError.isEmpty)const LinearProgressIndicator(),
        if(liveError.isNotEmpty)Text(liveError,style:TextStyle(color:Theme.of(context).colorScheme.error)),
        if(bytes!=null)SizedBox(height:380,child:PdfPreview(key:ValueKey(shownGeneration),build:(_)=>bytes,canChangePageFormat:false,canChangeOrientation:false,canDebug:false,allowPrinting:false,allowSharing:false)),
        if(bytes!=null&&shownGeneration!=generation)const Text('المعاينة السابقة؛ يجري تحديثها'),
        OutlinedButton.icon(onPressed:preview,icon:const Icon(Icons.open_in_full),label:const Text('فتح معاينة كاملة')),
      ],
    ])));
  }""")
for key in ['heading','subtitle','footer']:
    target='p' if key=='heading' else 't'
    print_rep(f"onChanged:(v)=>{target}['{key}']=v",f"onChanged:(v)=>_edit(()=>{target}['{key}']=v)")
print_rep("steps:const ['الورقة', 'الجدول', 'الصور', 'المعاينة']),","steps:const ['الورقة', 'الجدول', 'الصور', 'المعاينة']),livePanel(),")
# A manual preview error must not start another generation.
print_rep("catch(e){if(mounted)_edit(()=>error='$e');}","catch(e){if(mounted)setState(()=>error='$e');}")
p.write_text(s,encoding='utf-8')
print('Studio: debounced real PDF draft preview integrated.')


# Optional positioned PDF header canvas: normalized coordinates, immutable
# snapshots, and existing report media (no new arbitrary file access).
def canvas_patch(name,before,after):
    target=root/name
    src=target.read_text(encoding='utf-8')
    if src.count(before)!=1:raise AssertionError('Canvas anchor: '+name+' '+before[:100])
    target.write_text(src.replace(before,after,1),encoding='utf-8')

canvas_patch('lib/print_template.dart',"'subtitle':'','footer':'','font':", "'subtitle':'','footer':'','canvasHeight':120,'canvas':<dynamic>[],'font':")
canvas_patch('lib/print_template.dart',"    final ids=(page['fields'] as List)", """    final height=t['canvasHeight'], blocks=t['canvas'];
    if(height is! int||height<60||height>240||blocks is! List||blocks.length>12)throw const FormatException('مساحة التصميم غير صالحة');
    for(final raw in blocks){
      if(raw is! Map||!const {'kind','x','y','w','h','text','rowId','fieldId'}.containsAll(raw.keys)||!['text','image'].contains(raw['kind']))throw const FormatException('عنصر تصميم غير صالح');
      for(final key in ['x','y','w','h']){if(raw[key] is! int)throw const FormatException('إحداثيات غير صالحة');}
      final x=raw['x'] as int,y=raw['y'] as int,w=raw['w'] as int,h=raw['h'] as int;
      if(x<0||y<0||w<10||h<15||x+w>100||y+h>100)throw const FormatException('عنصر خارج مساحة التصميم');
      if(raw['kind']=='text'){
        if(raw['text'] is! String||(raw['text'] as String).length>100||raw.containsKey('rowId')||raw.containsKey('fieldId'))throw const FormatException('نص تصميم غير صالح');
      }else{
        if(raw['rowId'] is! String||raw['fieldId'] is! String||!RegExp(r'^[a-z][a-z0-9_]{2,79}||raw.containsKey('text'))throw const FormatException('مرجع صورة غير صالح');
      }
    }
    final ids=(page['fields'] as List)""")
# Reuse the same PDF media list used by normal exports; canvas is PDF-only.
canvas_patch('lib/advanced_forms_export.dart',"    doc.addPage(pw.MultiPage(pageFormat:", """    final blocks=(t['canvas'] as List).cast<Map>();
    final canvasHeight=(t['canvasHeight'] as int).toDouble();
    pw.Widget canvasBlock(Map b){
      double part(String k)=>(b[k] as int)/100;
      final w=usable*part('w'),h=canvasHeight*part('h');
      pw.Widget child;
      if(b['kind']=='image'){
        final ri=AdvancedForms.maps(p['rows']).indexWhere((r)=>r['id']==b['rowId']);
        final ci=PrintTemplate.fields(p).indexWhere((f)=>f['id']==b['fieldId']);
        final found=pics.where((item)=>item.media.row==ri+1&&item.media.column==ci&&ri>=0&&ci>=0);
        child=found.isEmpty?pw.Text('الصورة غير متاحة',style:pw.TextStyle(fontSize:9)):pw.Image(pw.MemoryImage(found.first.png),width:w,height:h,fit:pw.BoxFit.contain);
      }else{
        child=pw.Text(b['text'] as String,maxLines:3,style:pw.TextStyle(fontSize:math.min(n('fontSize'),h/3),color:c('bodyColor')),textAlign:pw.TextAlign.center);
      }
      return pw.Positioned(left:usable*part('x'),top:canvasHeight*part('y'),child:pw.Container(width:w,height:h,alignment:pw.Alignment.center,child:child));
    }
    doc.addPage(pw.MultiPage(pageFormat:""")
canvas_patch('lib/advanced_forms_export.dart',"pw.SizedBox(height:12),pw.Table(", """if(blocks.isNotEmpty)pw.Container(width:usable,height:canvasHeight,child:pw.Stack(children:[for(final b in blocks)canvasBlock(b)])),pw.SizedBox(height:12),pw.Table(""")
canvas_patch('lib/print_template_page.dart',"import 'print_template.dart';","import 'print_template.dart';\nimport 'print_media.dart';")
canvas_patch('lib/print_template_page.dart',"  List<Map<String,dynamic>> get fields=>", """  List<Map> get blocks=>(t['canvas'] as List).cast<Map>();
  int selected=-1;
  void addBlock(String kind,{ReportMedia? media}){
    if(blocks.length>=12)return;
    _edit((){
      blocks.add(<String,dynamic>{'kind':kind,'x':0,'y':0,'w':40,'h':30,if(kind=='text')'text':'نص جديد',if(media!=null)...{'rowId':AdvancedForms.maps(p['rows'])[media.row-1]['id'],'fieldId':PrintTemplate.fields({...p,'printTemplate':t})[media.column]['id']}});
      selected=blocks.length-1;
    });
  }
  Future<void> choosePicture()async{
    final snapshot=AdvancedForms.copy({...p,'printTemplate':t});
    final media=ReportMedia.read(snapshot).where((m)=>m.picture).toList();
    if(media.isEmpty){_edit(()=>error='أضف صوراً إلى حقول السجلات المرئية أولاً');return;}
    final chosen=await showDialog<ReportMedia>(context:context,builder:(ctx)=>SimpleDialog(title:const Text('صورة من السجلات'),children:[for(final m in media)SimpleDialogOption(onPressed:()=>Navigator.pop(ctx,m),child:Text('سجل '+m.row.toString()+' • '+m.name))]));
    if(chosen!=null&&mounted){_edit(()=>t['includeImages']=true);addBlock('image',media:chosen);}
  }
  Widget freeCanvas(){
    final chosen=selected>=0&&selected<blocks.length?blocks[selected]:null;
    final height=(t['canvasHeight'] as int).toDouble();
    Widget coordinate(String k,String label,int min,int max){
      final b=chosen!;
      return ListTile(title:Text(label),trailing:Text(b[k].toString()),subtitle:Slider(value:(b[k] as int).toDouble(),min:min.toDouble(),max:max.toDouble(),onChanged:max==min?null:(v)=>_edit(()=>b[k]=v.round())));
    }
    return Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Text('مساحة تصميم حرة — PDF',style:Theme.of(context).textTheme.titleMedium),
      const Text('اسحب عناصر العنوان والصور داخل المساحة فوق الجدول. لا تؤثر هذه المساحة في Word أو Excel.'),
      number('canvasHeight','ارتفاع مساحة التصميم (نقطة)'),
      LayoutBuilder(builder:(context,box){
        final width=box.maxWidth;
        return SizedBox(height:height,child:Stack(clipBehavior:Clip.hardEdge,children:[
          Positioned.fill(child:DecoratedBox(decoration:BoxDecoration(border:Border.all(color:Theme.of(context).colorScheme.outline),color:Theme.of(context).colorScheme.surface))),
          for(var i=0;i<blocks.length;i++)Positioned(
            left:width*(blocks[i]['x'] as int)/100,top:height*(blocks[i]['y'] as int)/100,
            width:width*(blocks[i]['w'] as int)/100,height:height*(blocks[i]['h'] as int)/100,
            child:GestureDetector(
              onTap:()=>_edit(()=>selected=i),
              onPanUpdate:(d)=>_edit((){
                selected=i;final b=blocks[i];
                b['x']=((b['x'] as int)+d.delta.dx*100/width).round().clamp(0,100-(b['w'] as int)).toInt();
                b['y']=((b['y'] as int)+d.delta.dy*100/height).round().clamp(0,100-(b['h'] as int)).toInt();
              }),
              child:Container(decoration:BoxDecoration(color:Theme.of(context).colorScheme.secondaryContainer,border:Border.all(color:selected==i?Theme.of(context).colorScheme.primary:Theme.of(context).colorScheme.outline,width:selected==i?2:1)),alignment:Alignment.center,child:blocks[i]['kind']=='image'?const Icon(Icons.image_outlined):Text(blocks[i]['text'] as String,maxLines:2,overflow:TextOverflow.ellipsis,textAlign:TextAlign.center)),
            ),
          ),
        ]));
      }),
      Wrap(spacing:8,children:[
        OutlinedButton.icon(onPressed:blocks.length>=12?null:()=>addBlock('text'),icon:const Icon(Icons.text_fields),label:const Text('نص')),
        OutlinedButton.icon(onPressed:blocks.length>=12?null:choosePicture,icon:const Icon(Icons.add_photo_alternate_outlined),label:const Text('صورة')),
        if(chosen!=null)OutlinedButton.icon(onPressed:()=>_edit((){blocks.removeAt(selected);selected=-1;}),icon:const Icon(Icons.delete_outline),label:const Text('حذف العنصر')),
      ]),
      if(chosen!=null)...[
        if(chosen['kind']=='text')TextFormField(key:ObjectKey(chosen),initialValue:chosen['text'] as String,maxLength:100,onChanged:(v)=>_edit(()=>chosen['text']=v)),
        coordinate('x','الموضع الأفقي',0,100-(chosen['w'] as int)),
        coordinate('y','الموضع العمودي',0,100-(chosen['h'] as int)),
        coordinate('w','العرض',10,100-(chosen['x'] as int)),
        coordinate('h','الارتفاع',15,100-(chosen['y'] as int)),
      ],
      const Text('المعاينة المباشرة لملف PDF تعرض النتيجة الفعلية.'),
    ])));
  }
  List<Map<String,dynamic>> get fields=>""")
canvas_patch('lib/print_template_page.dart',"number('imageSize','الحجم الأقصى للصورة (نقطة)'),","number('imageSize','الحجم الأقصى للصورة (نقطة)'),freeCanvas(),")
canvas_patch('lib/print_template_page.dart',"t=AdvancedForms.copy(PrintTemplate.defaults);revision++;","t=AdvancedForms.copy(PrintTemplate.defaults);selected=-1;revision++;")
canvas_patch('lib/print_template.dart',"  static const ranges = <String,List<int>>{","  static const ranges = <String,List<int>>{'canvasHeight':[60,240],")
# Test persistence, bounding and actual PDF export with a positioned element.
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'", """ test('positioned PDF canvas preserves layout and rejects out-of-bounds blocks',()async{
 final p=mediaPage();
 final t=p['printTemplate'] as Map;
 t['canvasHeight']=100;
 t['canvas']=[{'kind':'text','x':5,'y':5,'w':60,'h':30,'text':'عنوان حر'},{'kind':'image','x':65,'y':5,'w':30,'h':80,'rowId':(p['rows'] as List).first['id'],'fieldId':(p['fields'] as List).first['id']}];
 AdvancedForms.validatePage(p);
 final restored=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));
 final restoredPage=(restored['pages'] as List).single as Map;
 expect((restoredPage['printTemplate'] as Map)['canvas'],t['canvas']);
 final pdf=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(pdf.take(4).toList()),'%PDF');
 (t['canvas'] as List).first['w']=100;
 expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
print('Studio: bounded positioned PDF header canvas integrated with actual exporter.')
).hasMatch(raw['rowId'] as String)||!RegExp(r'^[a-z][a-z0-9_]{2,79}||raw.containsKey('text'))throw const FormatException('مرجع صورة غير صالح');
      }
    }
    final ids=(page['fields'] as List)""")
# Reuse the same PDF media list used by normal exports; canvas is PDF-only.
canvas_patch('lib/advanced_forms_export.dart',"    doc.addPage(pw.MultiPage(pageFormat:", """    final blocks=(t['canvas'] as List).cast<Map>();
    final canvasHeight=(t['canvasHeight'] as int).toDouble();
    pw.Widget canvasBlock(Map b){
      double part(String k)=>(b[k] as int)/100;
      final w=usable*part('w'),h=canvasHeight*part('h');
      pw.Widget child;
      if(b['kind']=='image'){
        final ri=AdvancedForms.maps(p['rows']).indexWhere((r)=>r['id']==b['rowId']);
        final ci=PrintTemplate.fields(p).indexWhere((f)=>f['id']==b['fieldId']);
        final found=pics.where((item)=>item.media.row==ri+1&&item.media.column==ci&&ri>=0&&ci>=0);
        child=found.isEmpty?pw.Text('الصورة غير متاحة',style:pw.TextStyle(fontSize:9)):pw.Image(pw.MemoryImage(found.first.png),width:w,height:h,fit:pw.BoxFit.contain);
      }else{
        child=pw.Text(b['text'] as String,maxLines:3,style:pw.TextStyle(fontSize:math.min(n('fontSize'),h/3),color:c('bodyColor')),textAlign:pw.TextAlign.center);
      }
      return pw.Positioned(left:usable*part('x'),top:canvasHeight*part('y'),child:pw.Container(width:w,height:h,alignment:pw.Alignment.center,child:child));
    }
    doc.addPage(pw.MultiPage(pageFormat:""")
canvas_patch('lib/advanced_forms_export.dart',"pw.SizedBox(height:12),pw.Table(", """if(blocks.isNotEmpty)pw.Container(width:usable,height:canvasHeight,child:pw.Stack(children:[for(final b in blocks)canvasBlock(b)])),pw.SizedBox(height:12),pw.Table(""")
canvas_patch('lib/print_template_page.dart',"import 'print_template.dart';","import 'print_template.dart';\nimport 'print_media.dart';")
canvas_patch('lib/print_template_page.dart',"  List<Map<String,dynamic>> get fields=>", """  List<Map> get blocks=>(t['canvas'] as List).cast<Map>();
  int selected=-1;
  void addBlock(String kind,{ReportMedia? media}){
    if(blocks.length>=12)return;
    _edit((){
      blocks.add(<String,dynamic>{'kind':kind,'x':0,'y':0,'w':40,'h':30,if(kind=='text')'text':'نص جديد',if(media!=null)...{'rowId':AdvancedForms.maps(p['rows'])[media.row-1]['id'],'fieldId':PrintTemplate.fields({...p,'printTemplate':t})[media.column]['id']}});
      selected=blocks.length-1;
    });
  }
  Future<void> choosePicture()async{
    final snapshot=AdvancedForms.copy({...p,'printTemplate':t});
    final media=ReportMedia.read(snapshot).where((m)=>m.picture).toList();
    if(media.isEmpty){_edit(()=>error='أضف صوراً إلى حقول السجلات المرئية أولاً');return;}
    final chosen=await showDialog<ReportMedia>(context:context,builder:(ctx)=>SimpleDialog(title:const Text('صورة من السجلات'),children:[for(final m in media)SimpleDialogOption(onPressed:()=>Navigator.pop(ctx,m),child:Text('سجل '+m.row.toString()+' • '+m.name))]));
    if(chosen!=null&&mounted){_edit(()=>t['includeImages']=true);addBlock('image',media:chosen);}
  }
  Widget freeCanvas(){
    final chosen=selected>=0&&selected<blocks.length?blocks[selected]:null;
    final height=(t['canvasHeight'] as int).toDouble();
    Widget coordinate(String k,String label,int min,int max){
      final b=chosen!;
      return ListTile(title:Text(label),trailing:Text(b[k].toString()),subtitle:Slider(value:(b[k] as int).toDouble(),min:min.toDouble(),max:max.toDouble(),onChanged:max==min?null:(v)=>_edit(()=>b[k]=v.round())));
    }
    return Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Text('مساحة تصميم حرة — PDF',style:Theme.of(context).textTheme.titleMedium),
      const Text('اسحب عناصر العنوان والصور داخل المساحة فوق الجدول. لا تؤثر هذه المساحة في Word أو Excel.'),
      number('canvasHeight','ارتفاع مساحة التصميم (نقطة)'),
      LayoutBuilder(builder:(context,box){
        final width=box.maxWidth;
        return SizedBox(height:height,child:Stack(clipBehavior:Clip.hardEdge,children:[
          Positioned.fill(child:DecoratedBox(decoration:BoxDecoration(border:Border.all(color:Theme.of(context).colorScheme.outline),color:Theme.of(context).colorScheme.surface))),
          for(var i=0;i<blocks.length;i++)Positioned(
            left:width*(blocks[i]['x'] as int)/100,top:height*(blocks[i]['y'] as int)/100,
            width:width*(blocks[i]['w'] as int)/100,height:height*(blocks[i]['h'] as int)/100,
            child:GestureDetector(
              onTap:()=>_edit(()=>selected=i),
              onPanUpdate:(d)=>_edit((){
                selected=i;final b=blocks[i];
                b['x']=((b['x'] as int)+d.delta.dx*100/width).round().clamp(0,100-(b['w'] as int)).toInt();
                b['y']=((b['y'] as int)+d.delta.dy*100/height).round().clamp(0,100-(b['h'] as int)).toInt();
              }),
              child:Container(decoration:BoxDecoration(color:Theme.of(context).colorScheme.secondaryContainer,border:Border.all(color:selected==i?Theme.of(context).colorScheme.primary:Theme.of(context).colorScheme.outline,width:selected==i?2:1)),alignment:Alignment.center,child:blocks[i]['kind']=='image'?const Icon(Icons.image_outlined):Text(blocks[i]['text'] as String,maxLines:2,overflow:TextOverflow.ellipsis,textAlign:TextAlign.center)),
            ),
          ),
        ]));
      }),
      Wrap(spacing:8,children:[
        OutlinedButton.icon(onPressed:blocks.length>=12?null:()=>addBlock('text'),icon:const Icon(Icons.text_fields),label:const Text('نص')),
        OutlinedButton.icon(onPressed:blocks.length>=12?null:choosePicture,icon:const Icon(Icons.add_photo_alternate_outlined),label:const Text('صورة')),
        if(chosen!=null)OutlinedButton.icon(onPressed:()=>_edit((){blocks.removeAt(selected);selected=-1;}),icon:const Icon(Icons.delete_outline),label:const Text('حذف العنصر')),
      ]),
      if(chosen!=null)...[
        if(chosen['kind']=='text')TextFormField(key:ObjectKey(chosen),initialValue:chosen['text'] as String,maxLength:100,onChanged:(v)=>_edit(()=>chosen['text']=v)),
        coordinate('x','الموضع الأفقي',0,100-(chosen['w'] as int)),
        coordinate('y','الموضع العمودي',0,100-(chosen['h'] as int)),
        coordinate('w','العرض',10,100-(chosen['x'] as int)),
        coordinate('h','الارتفاع',15,100-(chosen['y'] as int)),
      ],
      const Text('المعاينة المباشرة لملف PDF تعرض النتيجة الفعلية.'),
    ])));
  }
  List<Map<String,dynamic>> get fields=>""")
canvas_patch('lib/print_template_page.dart',"number('imageSize','الحجم الأقصى للصورة (نقطة)'),","number('imageSize','الحجم الأقصى للصورة (نقطة)'),freeCanvas(),")
canvas_patch('lib/print_template_page.dart',"t=AdvancedForms.copy(PrintTemplate.defaults);revision++;","t=AdvancedForms.copy(PrintTemplate.defaults);selected=-1;revision++;")
canvas_patch('lib/print_template.dart',"  static const ranges = <String,List<int>>{","  static const ranges = <String,List<int>>{'canvasHeight':[60,240],")
# Test persistence, bounding and actual PDF export with a positioned element.
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'", """ test('positioned PDF canvas preserves layout and rejects out-of-bounds blocks',()async{
 final p=mediaPage();
 final t=p['printTemplate'] as Map;
 t['canvasHeight']=100;
 t['canvas']=[{'kind':'text','x':5,'y':5,'w':60,'h':30,'text':'عنوان حر'},{'kind':'image','x':65,'y':5,'w':30,'h':80,'rowId':(p['rows'] as List).first['id'],'fieldId':(p['fields'] as List).first['id']}];
 AdvancedForms.validatePage(p);
 final restored=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));
 final restoredPage=(restored['pages'] as List).single as Map;
 expect((restoredPage['printTemplate'] as Map)['canvas'],t['canvas']);
 final pdf=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(pdf.take(4).toList()),'%PDF');
 (t['canvas'] as List).first['w']=100;
 expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
print('Studio: bounded positioned PDF header canvas integrated with actual exporter.')
).hasMatch(raw['fieldId'] as String)||raw.containsKey('text'))throw const FormatException('مرجع صورة غير صالح');
      }
    }
    final ids=(page['fields'] as List)""")
# Reuse the same PDF media list used by normal exports; canvas is PDF-only.
canvas_patch('lib/advanced_forms_export.dart',"    doc.addPage(pw.MultiPage(pageFormat:", """    final blocks=(t['canvas'] as List).cast<Map>();
    final canvasHeight=(t['canvasHeight'] as int).toDouble();
    pw.Widget canvasBlock(Map b){
      double part(String k)=>(b[k] as int)/100;
      final w=usable*part('w'),h=canvasHeight*part('h');
      pw.Widget child;
      if(b['kind']=='image'){
        final ri=AdvancedForms.maps(p['rows']).indexWhere((r)=>r['id']==b['rowId']);
        final ci=PrintTemplate.fields(p).indexWhere((f)=>f['id']==b['fieldId']);
        final found=pics.where((item)=>item.media.row==ri+1&&item.media.column==ci&&ri>=0&&ci>=0);
        child=found.isEmpty?pw.Text('الصورة غير متاحة',style:pw.TextStyle(fontSize:9)):pw.Image(pw.MemoryImage(found.first.png),width:w,height:h,fit:pw.BoxFit.contain);
      }else{
        child=pw.Text(b['text'] as String,maxLines:3,style:pw.TextStyle(fontSize:math.min(n('fontSize'),h/3),color:c('bodyColor')),textAlign:pw.TextAlign.center);
      }
      return pw.Positioned(left:usable*part('x'),top:canvasHeight*part('y'),child:pw.Container(width:w,height:h,alignment:pw.Alignment.center,child:child));
    }
    doc.addPage(pw.MultiPage(pageFormat:""")
canvas_patch('lib/advanced_forms_export.dart',"pw.SizedBox(height:12),pw.Table(", """if(blocks.isNotEmpty)pw.Container(width:usable,height:canvasHeight,child:pw.Stack(children:[for(final b in blocks)canvasBlock(b)])),pw.SizedBox(height:12),pw.Table(""")
canvas_patch('lib/print_template_page.dart',"import 'print_template.dart';","import 'print_template.dart';\nimport 'print_media.dart';")
canvas_patch('lib/print_template_page.dart',"  List<Map<String,dynamic>> get fields=>", """  List<Map> get blocks=>(t['canvas'] as List).cast<Map>();
  int selected=-1;
  void addBlock(String kind,{ReportMedia? media}){
    if(blocks.length>=12)return;
    _edit((){
      blocks.add(<String,dynamic>{'kind':kind,'x':0,'y':0,'w':40,'h':30,if(kind=='text')'text':'نص جديد',if(media!=null)...{'rowId':AdvancedForms.maps(p['rows'])[media.row-1]['id'],'fieldId':PrintTemplate.fields({...p,'printTemplate':t})[media.column]['id']}});
      selected=blocks.length-1;
    });
  }
  Future<void> choosePicture()async{
    final snapshot=AdvancedForms.copy({...p,'printTemplate':t});
    final media=ReportMedia.read(snapshot).where((m)=>m.picture).toList();
    if(media.isEmpty){_edit(()=>error='أضف صوراً إلى حقول السجلات المرئية أولاً');return;}
    final chosen=await showDialog<ReportMedia>(context:context,builder:(ctx)=>SimpleDialog(title:const Text('صورة من السجلات'),children:[for(final m in media)SimpleDialogOption(onPressed:()=>Navigator.pop(ctx,m),child:Text('سجل '+m.row.toString()+' • '+m.name))]));
    if(chosen!=null&&mounted){_edit(()=>t['includeImages']=true);addBlock('image',media:chosen);}
  }
  Widget freeCanvas(){
    final chosen=selected>=0&&selected<blocks.length?blocks[selected]:null;
    final height=(t['canvasHeight'] as int).toDouble();
    Widget coordinate(String k,String label,int min,int max){
      final b=chosen!;
      return ListTile(title:Text(label),trailing:Text(b[k].toString()),subtitle:Slider(value:(b[k] as int).toDouble(),min:min.toDouble(),max:max.toDouble(),onChanged:max==min?null:(v)=>_edit(()=>b[k]=v.round())));
    }
    return Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Text('مساحة تصميم حرة — PDF',style:Theme.of(context).textTheme.titleMedium),
      const Text('اسحب عناصر العنوان والصور داخل المساحة فوق الجدول. لا تؤثر هذه المساحة في Word أو Excel.'),
      number('canvasHeight','ارتفاع مساحة التصميم (نقطة)'),
      LayoutBuilder(builder:(context,box){
        final width=box.maxWidth;
        return SizedBox(height:height,child:Stack(clipBehavior:Clip.hardEdge,children:[
          Positioned.fill(child:DecoratedBox(decoration:BoxDecoration(border:Border.all(color:Theme.of(context).colorScheme.outline),color:Theme.of(context).colorScheme.surface))),
          for(var i=0;i<blocks.length;i++)Positioned(
            left:width*(blocks[i]['x'] as int)/100,top:height*(blocks[i]['y'] as int)/100,
            width:width*(blocks[i]['w'] as int)/100,height:height*(blocks[i]['h'] as int)/100,
            child:GestureDetector(
              onTap:()=>_edit(()=>selected=i),
              onPanUpdate:(d)=>_edit((){
                selected=i;final b=blocks[i];
                b['x']=((b['x'] as int)+d.delta.dx*100/width).round().clamp(0,100-(b['w'] as int)).toInt();
                b['y']=((b['y'] as int)+d.delta.dy*100/height).round().clamp(0,100-(b['h'] as int)).toInt();
              }),
              child:Container(decoration:BoxDecoration(color:Theme.of(context).colorScheme.secondaryContainer,border:Border.all(color:selected==i?Theme.of(context).colorScheme.primary:Theme.of(context).colorScheme.outline,width:selected==i?2:1)),alignment:Alignment.center,child:blocks[i]['kind']=='image'?const Icon(Icons.image_outlined):Text(blocks[i]['text'] as String,maxLines:2,overflow:TextOverflow.ellipsis,textAlign:TextAlign.center)),
            ),
          ),
        ]));
      }),
      Wrap(spacing:8,children:[
        OutlinedButton.icon(onPressed:blocks.length>=12?null:()=>addBlock('text'),icon:const Icon(Icons.text_fields),label:const Text('نص')),
        OutlinedButton.icon(onPressed:blocks.length>=12?null:choosePicture,icon:const Icon(Icons.add_photo_alternate_outlined),label:const Text('صورة')),
        if(chosen!=null)OutlinedButton.icon(onPressed:()=>_edit((){blocks.removeAt(selected);selected=-1;}),icon:const Icon(Icons.delete_outline),label:const Text('حذف العنصر')),
      ]),
      if(chosen!=null)...[
        if(chosen['kind']=='text')TextFormField(key:ObjectKey(chosen),initialValue:chosen['text'] as String,maxLength:100,onChanged:(v)=>_edit(()=>chosen['text']=v)),
        coordinate('x','الموضع الأفقي',0,100-(chosen['w'] as int)),
        coordinate('y','الموضع العمودي',0,100-(chosen['h'] as int)),
        coordinate('w','العرض',10,100-(chosen['x'] as int)),
        coordinate('h','الارتفاع',15,100-(chosen['y'] as int)),
      ],
      const Text('المعاينة المباشرة لملف PDF تعرض النتيجة الفعلية.'),
    ])));
  }
  List<Map<String,dynamic>> get fields=>""")
canvas_patch('lib/print_template_page.dart',"number('imageSize','الحجم الأقصى للصورة (نقطة)'),","number('imageSize','الحجم الأقصى للصورة (نقطة)'),freeCanvas(),")
canvas_patch('lib/print_template_page.dart',"t=AdvancedForms.copy(PrintTemplate.defaults);revision++;","t=AdvancedForms.copy(PrintTemplate.defaults);selected=-1;revision++;")
canvas_patch('lib/print_template.dart',"  static const ranges = <String,List<int>>{","  static const ranges = <String,List<int>>{'canvasHeight':[60,240],")
# Test persistence, bounding and actual PDF export with a positioned element.
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'", """ test('positioned PDF canvas preserves layout and rejects out-of-bounds blocks',()async{
 final p=mediaPage();
 final t=p['printTemplate'] as Map;
 t['canvasHeight']=100;
 t['canvas']=[{'kind':'text','x':5,'y':5,'w':60,'h':30,'text':'عنوان حر'},{'kind':'image','x':65,'y':5,'w':30,'h':80,'rowId':(p['rows'] as List).first['id'],'fieldId':(p['fields'] as List).first['id']}];
 AdvancedForms.validatePage(p);
 final restored=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));
 final restoredPage=(restored['pages'] as List).single as Map;
 expect((restoredPage['printTemplate'] as Map)['canvas'],t['canvas']);
 final pdf=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(pdf.take(4).toList()),'%PDF');
 (t['canvas'] as List).first['w']=100;
 expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
print('Studio: bounded positioned PDF header canvas integrated with actual exporter.')
