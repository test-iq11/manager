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

# Read-only, typed cross-page relationship queries. Never mutate either table,
# never join hidden fields, and flag duplicate keys rather than choosing a row.
p='lib/advanced_forms_page.dart'
rep(p,"BatchRecordsPage(page: AdvancedForms.copy(original))","BatchRecordsPage(page: AdvancedForms.copy(original), relatedPages: AdvancedForms.maps(AdvancedForms.copy(doc)['pages']).where((p)=>p['id']!=original['id']).toList())")
p='lib/batch_records.dart'
rep(p,"  static Map<String, Map> fields(Map page) => RowWorkflow.fields(page);","""  static Map<String, Map> fields(Map page) => RowWorkflow.fields(page);
  static Map<String,Map> relationFields(Map page)=>Map<String,Map>.of(fields(page))..removeWhere((_,f)=>!['text','number'].contains(f['type']));
  static List<Map<String,dynamic>> join(Map source,Map target,String left,String right){
    final a=relationFields(source)[left],b=relationFields(target)[right];
    if(a==null||b==null||a['type']!=b['type'])throw const FormatException('اختر حقلين ظاهرين من النوع نفسه');
    final index=<Object,List<Map<String,dynamic>>>{};
    Object? key(dynamic value){
      if(a['type']=='number')return value is num&&value.isFinite?value:null;
      return value is String&&value.trim().isNotEmpty?value:null;
    }
    for(final row in AdvancedForms.maps(target['rows'])){
      final values=row['values'] as Map;
      final k=AdvancedForms.visible(b,values,AdvancedForms.maps(target['fields']))?key(values[right]):null;
      if(k!=null)index.putIfAbsent(k,()=>[]).add(row);
    }
    final result=<Map<String,dynamic>>[];
    for(final row in AdvancedForms.maps(source['rows'])){
      final values=row['values'] as Map;
      final k=AdvancedForms.visible(a,values,AdvancedForms.maps(source['fields']))?key(values[left]):null;
      final hits=k==null?null:index[k];
      result.add({'sourceId':row['id'],'key':k,'status':hits==null?'missing':hits.length==1?'matched':'ambiguous',
        if(hits?.length==1)'targetId':hits!.single['id'],
        if(hits?.length==1)'values':{for(final f in fields(target).entries)if(AdvancedForms.visible(f.value,hits!.single['values'] as Map,AdvancedForms.maps(target['fields'])))f.key:AdvancedForms.value(f.value,hits.single['values'] as Map,AdvancedForms.maps(target['fields']))}});
    }
    return result;
  }""")
rep(p,"const BatchRecordsPage({super.key, required this.page});","const BatchRecordsPage({super.key, required this.page,this.relatedPages=const []});")
rep(p,"  final Map<String, dynamic> page;","  final Map<String, dynamic> page;\n  final List<Map<String,dynamic>> relatedPages;")
rep(p,"        const SizedBox(height: 16),","""        const SizedBox(height: 16),
        OutlinedButton.icon(onPressed:widget.relatedPages.isEmpty?null:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>RelationQueryPage(source:widget.page,targets:widget.relatedPages))),icon:const Icon(Icons.account_tree_outlined),label:const Text('استعلام العلاقات بين الجداول')),""")
pending[p]+="""

class RelationQueryPage extends StatefulWidget{
  const RelationQueryPage({super.key,required this.source,required this.targets});
  final Map<String,dynamic> source;
  final List<Map<String,dynamic>> targets;
  @override State<RelationQueryPage> createState()=>_RelationQueryPageState();
}
class _RelationQueryPageState extends State<RelationQueryPage>{
  int targetIndex=0;
  String? left,right;
  String error='';
  List<Map<String,dynamic>>? result;
  Map<String,dynamic> get target=>widget.targets[targetIndex];
  Map<String,Map> get leftFields=>BatchRecords.relationFields(widget.source);
  Map<String,Map> get rightFields=>BatchRecords.relationFields(target)..removeWhere((_,f)=>f['type']!=leftFields[left]?['type']);
  void reset(){result=null;error='';}
  Widget pick(String label,String? selected,Map<String,Map> options,ValueChanged<String?> changed)=>DropdownButtonFormField<String>(
    key:ValueKey(label+targetIndex.toString()+(selected??'')),
    initialValue:options.containsKey(selected)?selected:null,
    isExpanded:true,decoration:InputDecoration(labelText:label),
    items:[for(final e in options.entries)DropdownMenuItem(value:e.key,child:Text(e.value['label'].toString()))],onChanged:changed);
  void run(){
    try{final rows=BatchRecords.join(widget.source,target,left!,right!);setState((){result=rows;error='';});}
    catch(e){setState((){result=null;error=e.toString();});}
  }
  @override Widget build(BuildContext context){
    final rows=result;
    final labels=BatchRecords.fields(target);
    return Scaffold(appBar:AppBar(title:const Text('استعلام العلاقات المحلية')),
      body:ListView(padding:const EdgeInsets.all(16),children:[
        const Text('مطابقة السجلات بين جدولين دون تعديل البيانات. المفاتيح المكررة تظهر كتعارض، ولا تُختار نتيجة عشوائية.'),
        DropdownButtonFormField<int>(initialValue:targetIndex,isExpanded:true,decoration:const InputDecoration(labelText:'الجدول المرتبط'),
          items:[for(var i=0;i<widget.targets.length;i++)DropdownMenuItem(value:i,child:Text(widget.targets[i]['title'].toString()))],
          onChanged:(v){if(v!=null)setState((){targetIndex=v;right=null;reset();});}),
        pick('الحقل في الجدول الحالي',left,leftFields,(v)=>setState((){left=v;right=null;reset();})),
        pick('الحقل في الجدول المرتبط',right,rightFields,(v)=>setState((){right=v;reset();})),
        const SizedBox(height:12),
        FilledButton.icon(onPressed:left==null||right==null?null:run,icon:const Icon(Icons.search),label:const Text('تحقق من العلاقة')),
        if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
        if(rows!=null)...[
          Text('مطابق: '+rows.where((r)=>r['status']=='matched').length.toString()+' | مفقود: '+rows.where((r)=>r['status']=='missing').length.toString()+' | تعارض: '+rows.where((r)=>r['status']=='ambiguous').length.toString()),
          for(final row in rows.take(100))Card(child:ListTile(
            title:Text(AdvancedForms.display(row['key'])),
            subtitle:Text(row['status']=='matched'?labels.entries.map((e)=>e.value['label'].toString()+': '+AdvancedForms.display((row['values'] as Map)[e.key])).join(' • '):row['status']=='ambiguous'?'أكثر من سجل يحمل المفتاح نفسه':'لم يوجد سجل مرتبط'),
            trailing:Icon(row['status']=='matched'?Icons.check_circle_outline:Icons.warning_amber_outlined))),
          if(rows.length>100)const Text('تُعرض أول ١٠٠ نتيجة، والعداد يشمل جميع السجلات.'),
        ],
      ]));
  }
}
"""
p='test/batch_records_test.dart'
rep(p,"void main() {","""void main() {
  test('relationship query flags duplicate and missing keys, protects hidden fields',(){
    final a=sample(),b=sample();
    final joined=BatchRecords.join(a,b,'group','group');
    expect(joined.map((r)=>r['status']),['ambiguous','ambiguous','matched']);
    expect((joined.last['values'] as Map).containsKey('secret'),isFalse);
    expect(joined.last['targetId'],'row_three');
    (b['rows'] as List).removeLast();
    expect(BatchRecords.join(a,b,'group','group').last['status'],'missing');
    expect(()=>BatchRecords.join(a,b,'secret','group'),throwsFormatException);
    expect(()=>BatchRecords.join(a,b,'grade','group'),throwsFormatException);
    expect((a['rows'] as List).length,3);
  });""")

# Persistent relationship definitions: validate in the real workspace contract.
p='lib/advanced_forms_model.dart'
rep(p,"    return d;","""    for(final p in pages){
      for(final relation in maps(p['relations']??[])){
        final related=pages.where((q)=>q['id']==relation['target']).toList();
        if(related.length!=1||related.single['id']==p['id'])throw const FormatException('وجهة علاقة غير صالحة');
        final local=maps(p['fields']).firstWhere((f)=>f['id']==relation['left']);
        final remote=maps(related.single['fields']).where((f)=>f['id']==relation['right']).toList();
        if(remote.length!=1||remote.single['type']!=local['type'])throw const FormatException('حقل علاقة غير صالح');
      }
    }
    return d;""")
rep(p,"    PrintTemplate.read(p);","""    final relations=p['relations']??[];
    if(relations is! List||relations.length>20)throw const FormatException('تعريف العلاقات غير صالح');
    final relationIds=<String>{};
    for(final raw in relations){
      if(raw is! Map||raw.keys.any((k)=>!['id','name','target','left','right'].contains(k))||
         !id(raw['id'])||!relationIds.add(raw['id'] as String)||!text(raw['name'],80)||!id(raw['target'])||
         !id(raw['right'])||!['text','number'].contains(byId[raw['left']]?['type']))throw const FormatException('علاقة غير صالحة');
    }
    PrintTemplate.read(p);""")
p='lib/batch_records.dart'
rep(p,"  static List<Map<String, dynamic>> matching(","""  static Map<String,dynamic> copyRelated(Map source,Map target,String left,String right,String destination,String remote){
    final local=fields(source)[destination],other=fields(target)[remote];
    if(local==null||other==null||local['type']!=other['type']||!['text','number'].contains(local['type'])||destination==left)
      throw const FormatException('اختر حقلاً من النوع نفسه دون تعديل مفتاح الربط');
    final joined=join(source,target,left,right);
    if(joined.isEmpty||joined.any((r)=>r['status']!='matched'||!(r['values'] as Map).containsKey(remote)))throw const FormatException('أُلغي النقل: علاقات ناقصة أو متعارضة');
    final lookup={for(final r in joined)r['sourceId']:r['values'] as Map};
    final next=AdvancedForms.copy(source);
    for(final row in AdvancedForms.maps(next['rows'])){
      final values=Map<String,dynamic>.from(row['values'] as Map);
      if(!AdvancedForms.visible(local,values,AdvancedForms.maps(source['fields'])))throw const FormatException('الحقل المستهدف مخفي؛ أُلغي النقل');
      values[destination]=lookup[row['id']]![remote];
      final applied=RowWorkflow.run(source,values,event:'update');
      AdvancedForms.validateRow(source,applied.values);
      row['values']=applied.values;
    }
    AdvancedForms.validatePage(next);
    return next;
  }
  static List<Map<String, dynamic>> matching(""")
rep(p,"onPressed:widget.relatedPages.isEmpty?null:()=>Navigator.of(context).push(MaterialPageRoute(builder:(_)=>RelationQueryPage(source:widget.page,targets:widget.relatedPages)))","""onPressed:widget.relatedPages.isEmpty?null:()async{
          final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>RelationQueryPage(source:widget.page,targets:widget.relatedPages)));
          if(next!=null&&mounted)Navigator.pop(context,next);
        }""")
rep(p,"  int targetIndex=0;\n  String? left,right;","""  int targetIndex=0;
  String? left,right,destination,remote;
  late final draft=AdvancedForms.copy(widget.source);
  List<Map<String,dynamic>> get profiles=>AdvancedForms.maps(draft.putIfAbsent('relations',()=> <dynamic>[]));
  Map<String,dynamic>? copyPreview;
  bool changed=false;
  void selectProfile(Map profile){
    final index=widget.targets.indexWhere((p)=>p['id']==profile['target']);
    if(index<0)return;
    setState((){targetIndex=index;left=profile['left'] as String;right=profile['right'] as String;reset();});
    run();
  }
  Future<void> addProfile() async{
    if(left==null||right==null||profiles.length>=20||result==null)return;
    var name='';
    final accepted=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('اسم العلاقة'),content:TextFormField(maxLength:80,onChanged:(v)=>name=v),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('إضافة'))]));
    if(accepted!=true||!mounted||name.trim().isEmpty)return;
    setState((){profiles.add({'id':AdvancedForms.newId('relation'),'name':name.trim(),'target':target['id'],'left':left,'right':right});changed=true;copyPreview=null;});
  }
  void previewCopy(){
    try{final next=BatchRecords.copyRelated(draft,target,left!,right!,destination!,remote!);setState((){copyPreview=next;error='';});}
    catch(e){setState((){copyPreview=null;error=e.toString();});}
  }
  Future<void> commitCopy()async{
    final next=copyPreview;if(next==null)return;
    final ok=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('اعتماد نقل البيانات؟'),content:const Text('يُحفظ الجدول الحالي فقط بعد نسخة احتياطية وتحقق كامل. لا يعدل الجدول المرتبط.'),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('اعتماد'))]));
    if(ok==true&&mounted)Navigator.pop(context,next);
  }""")
rep(p,"  void reset(){result=null;error='';}","  void reset(){result=null;error='';destination=null;remote=null;copyPreview=null;}")
rep(p,"try{final rows=BatchRecords.join(widget.source,target,left!,right!);setState((){result=rows;error='';});}","try{final rows=BatchRecords.join(draft,target,left!,right!);setState((){result=rows;error='';copyPreview=null;});}")
rep(p,"const Text('مطابقة السجلات بين جدولين دون تعديل البيانات. المفاتيح المكررة تظهر كتعارض، ولا تُختار نتيجة عشوائية.'),","""const Text('علاقات محفوظة بمعرفات ثابتة. اختبر الربط دون تعديل، ثم انقل قيمة مرتبطة بعد التحقق من جميع السجلات.'),
        for(final profile in profiles)Card(child:ListTile(title:Text(profile['name'].toString()),onTap:()=>selectProfile(profile),trailing:IconButton(icon:const Icon(Icons.delete_outline),onPressed:()=>setState((){profiles.remove(profile);changed=true;copyPreview=null;})))),
        if(changed)FilledButton.icon(onPressed:()=>Navigator.pop(context,draft),icon:const Icon(Icons.save),label:const Text('حفظ تعريفات العلاقات')),""")
rep(p,"          if(rows.length>100)const Text('تُعرض أول ١٠٠ نتيجة، والعداد يشمل جميع السجلات.'),","""          if(rows.length>100)const Text('تُعرض أول ١٠٠ نتيجة، والعداد يشمل جميع السجلات.'),
          OutlinedButton.icon(onPressed:profiles.length<20?addProfile:null,icon:const Icon(Icons.bookmark_add_outlined),label:const Text('حفظ العلاقة باسم')),
          const Divider(),
          Text('نقل قيمة مرتبطة إلى الجدول الحالي',style:Theme.of(context).textTheme.titleMedium),
          pick('الحقل المحلي المستهدف',destination,BatchRecords.relationFields(draft)..remove(left),(v)=>setState((){destination=v;remote=null;copyPreview=null;})),
          pick('حقل القيمة من الجدول المرتبط',remote,BatchRecords.relationFields(target)..removeWhere((_,f)=>f['type']!=leftFields[destination]?['type']),(v)=>setState((){remote=v;copyPreview=null;})),
          FilledButton.tonalIcon(onPressed:destination==null||remote==null?null:previewCopy,icon:const Icon(Icons.calculate_outlined),label:const Text('اختبار نقل القيم')),
          if(copyPreview!=null)...[
            Text('نتيجة النقل — '+AdvancedForms.maps(copyPreview!['rows']).length.toString()+' سجل'),
            for(final row in AdvancedForms.maps(copyPreview!['rows']).take(20))ListTile(title:Text(row['id'].toString()),subtitle:Text(AdvancedForms.display((row['values'] as Map)[destination]))),
            FilledButton.icon(onPressed:commitCopy,icon:const Icon(Icons.save),label:const Text('حفظ النقل بعد النسخ الاحتياطي')),
          ],""")
p='test/batch_records_test.dart'
rep(p,"  test('query matches only selected numeric rows', () {","""  test('persistent relationship schema and typed atomic copying',(){
    final a=sample()..['id']='page_source',b=sample()..['id']='page_target';
    a['relations']=[{'id':'relation_one','name':'مطابقة','target':b['id'],'left':'grade','right':'grade'}];
    final doc={'schema':1,'pages':[a,b]};
    expect(AdvancedForms.decode(AdvancedForms.encode(doc))['pages'][0]['relations'],a['relations']);
    b['rows'][0]['values']['group']='ج';
    final next=BatchRecords.copyRelated(a,b,'grade','grade','group','group');
    expect(next['rows'][0]['values']['group'],'ج');
    expect(a['rows'][0]['values']['group'],'أ');
    (b['rows'] as List).removeLast();
    expect(()=>BatchRecords.copyRelated(a,b,'grade','grade','group','group'),throwsFormatException);
    expect(a['rows'][0]['values']['group'],'أ');
    a['relations'][0]['right']='missing';
    expect(()=>AdvancedForms.encode(doc),throwsFormatException);
  });
  test('query matches only selected numeric rows', () {""")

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

canvas_patch('lib/print_template.dart',"'subtitle':'','footer':'','font':", "'subtitle':'','footer':'','canvasHeight':120,'canvas':<dynamic>[],'canvasRepeat':false,'canvasSnap':false,'canvasFullPage':false,'canvasRulers':true,'font':")
canvas_patch('lib/print_template.dart',"    final ids=(page['fields'] as List)", """    if(t['canvasRepeat'] is! bool||t['canvasSnap'] is! bool||t['canvasFullPage'] is! bool||t['canvasRulers'] is! bool)throw const FormatException('إعدادات شبكة التصميم غير صالحة');
    final height=t['canvasHeight'], blocks=t['canvas'];
    if(height is! int||height<60||height>240||blocks is! List||blocks.length>32)throw const FormatException('مساحة التصميم غير صالحة');
    for(final raw in blocks){
      if(raw is! Map||!const {'kind','x','y','w','h','text','rowId','fieldId','color','fontSize','align','border','cells','numerator','denominator'}.containsAll(raw.keys)||!['text','image','field','rectangle','table','fraction','attachment'].contains(raw['kind']))throw const FormatException('عنصر تصميم غير صالح');
      for(final key in ['x','y','w','h']){if(raw[key] is! int)throw const FormatException('إحداثيات غير صالحة');}
      if(raw.containsKey('color')&&(raw['color'] is! String||!RegExp(r'^#[0-9a-fA-F]{6}$').hasMatch(raw['color'] as String)))throw const FormatException('لون عنصر غير صالح');
      if(raw.containsKey('fontSize')&&(raw['fontSize'] is! int||(raw['fontSize'] as int)<8||(raw['fontSize'] as int)>32))throw const FormatException('حجم خط العنصر غير صالح');
      if(raw.containsKey('align')&&!['left','center','right'].contains(raw['align']))throw const FormatException('محاذاة غير صالحة');
      if(raw.containsKey('border')&&(raw['border'] is! int||(raw['border'] as int)<1||(raw['border'] as int)>4))throw const FormatException('حدود غير صالحة');
      final x=raw['x'] as int,y=raw['y'] as int,w=raw['w'] as int,h=raw['h'] as int;
      if(x<0||y<0||w<10||h<15||x+w>100||y+h>100)throw const FormatException('عنصر خارج مساحة التصميم');
      if(raw['kind']!='table'&&raw.containsKey('cells')||raw['kind']!='fraction'&&(raw.containsKey('numerator')||raw.containsKey('denominator')))throw const FormatException('خصائص عنصر غير متوافقة');
      if(raw['kind']=='table'){
        final cells=raw['cells'];
        if(cells is! List||cells.isEmpty||cells.length>5||raw.containsKey('text')||raw.containsKey('rowId')||raw.containsKey('fieldId'))throw const FormatException('جدول تصميم غير صالح');
        final first=cells.first;
        if(first is! List||first.isEmpty||first.length>5)throw const FormatException('أعمدة جدول غير صالحة');
        for(final row in cells){if(row is! List||row.length!=first.length||row.any((v)=>v is! String||(v as String).length>80))throw const FormatException('خلايا جدول غير صالحة');}
      }else if(raw['kind']=='fraction'){
        for(final k in ['numerator','denominator']){if(raw[k] is! String||(raw[k] as String).trim().isEmpty||(raw[k] as String).length>40)throw const FormatException('كسر غير صالح');}
        if(raw.containsKey('text')||raw.containsKey('rowId')||raw.containsKey('fieldId'))throw const FormatException('خصائص كسر غير صالحة');
      }else if(raw['kind']=='text'){
        if(raw['text'] is! String||(raw['text'] as String).length>100||raw.containsKey('rowId')||raw.containsKey('fieldId'))throw const FormatException('نص تصميم غير صالح');
      }else if(raw['kind']=='rectangle'){
        if(raw.containsKey('text')||raw.containsKey('rowId')||raw.containsKey('fieldId'))throw const FormatException('شكل غير صالح');
      }else{
        if(raw['rowId'] is! String||raw['fieldId'] is! String||!RegExp(r'^[a-z][a-z0-9_]{2,79}$').hasMatch(raw['rowId'] as String)||!RegExp(r'^[a-z][a-z0-9_]{2,79}$').hasMatch(raw['fieldId'] as String)||raw.containsKey('text'))throw const FormatException('مرجع حقل غير صالح');
      }
    }
    final ids=(page['fields'] as List)""")
# Reuse the same PDF media list used by normal exports; canvas is PDF-only.
canvas_patch('lib/advanced_forms_export.dart',"    doc.addPage(pw.MultiPage(pageFormat:", """    final blocks=(t['canvas'] as List).cast<Map>();
    final canvasFullPage=t['canvasFullPage']==true&&blocks.isNotEmpty;
    final pageFormat=p['landscape']==true?format.landscape:format;
    final canvasHeight=canvasFullPage?pageFormat.height-2*n('margin')-0.5:(t['canvasHeight'] as int).toDouble();
    pw.Widget canvasBlock(Map b){
      double part(String k)=>(b[k] as int)/100;
      final w=usable*part('w'),h=canvasHeight*part('h');
      final color=b['color'] is String?PdfColor.fromInt(0xff000000|int.parse((b['color'] as String).substring(1),radix:16)):c('bodyColor');
      final alignment=switch(b['align']){'left'=>pw.TextAlign.left,'right'=>pw.TextAlign.right,_=>pw.TextAlign.center};
      pw.Widget child;
      if(b['kind']=='image'){
        final ri=AdvancedForms.maps(p['rows']).indexWhere((r)=>r['id']==b['rowId']);
        final ci=PrintTemplate.fields(p).indexWhere((f)=>f['id']==b['fieldId']);
        final found=pics.where((item)=>item.media.row==ri+1&&item.media.column==ci&&ri>=0&&ci>=0);
        child=found.isEmpty?pw.Text('الصورة غير متاحة',style:pw.TextStyle(fontSize:9)):pw.Image(pw.MemoryImage(found.first.png),width:w,height:h,fit:pw.BoxFit.contain);
      }else if(b['kind']=='table'){
        final cells=(b['cells'] as List).cast<List>();
        final rowHeight=h/cells.length;
        final fontSize=math.min((b['fontSize'] as int?)?.toDouble()??n('fontSize'),rowHeight/2);
        child=pw.Table(border:pw.TableBorder.all(color:color,width:(b['border'] as int? ?? 1).toDouble()),children:[
          for(final row in cells)pw.TableRow(children:[for(final v in row)pw.Container(height:rowHeight,alignment:pw.Alignment.center,child:pw.Text(v as String,maxLines:1,textAlign:alignment,style:pw.TextStyle(fontSize:fontSize,color:color)))])
        ]);
      }else if(b['kind']=='fraction'){
        final fs=math.min((b['fontSize'] as int?)?.toDouble()??n('fontSize'),h/3);
        child=pw.Column(mainAxisAlignment:pw.MainAxisAlignment.center,children:[
          pw.Text(b['numerator'] as String,maxLines:1,style:pw.TextStyle(fontSize:fs,color:color)),
          pw.Container(width:w,height:1,color:color),
          pw.Text(b['denominator'] as String,maxLines:1,style:pw.TextStyle(fontSize:fs,color:color)),
        ]);
      }else if(b['kind']=='rectangle'){
        child=pw.Container(width:w,height:h,decoration:pw.BoxDecoration(border:pw.Border.all(color:color,width:(b['border'] as int? ?? 1).toDouble())));
      }else{
        var content=b['text']?.toString()??'';
        if(b['kind']=='attachment'){
          content=ReportMedia.attachmentText(p,t,b);
        }else if(b['kind']=='field'){
          final rows=AdvancedForms.maps(p['rows']).where((r)=>r['id']==b['rowId']);
          final fields=PrintTemplate.fields(p).where((f)=>f['id']==b['fieldId']&&!['image','file','attachment'].contains(f['type']));
          final allFields=AdvancedForms.maps(p['fields']);
          final values=rows.isEmpty?null:rows.first['values'] as Map;
          content=values==null||fields.isEmpty||!AdvancedForms.visible(fields.first,values,allFields)?'الحقل غير متاح':AdvancedForms.display(AdvancedForms.value(fields.first,values,allFields));
        }
        child=pw.Text(content,maxLines:3,style:pw.TextStyle(fontSize:math.min((b['fontSize'] as int?)?.toDouble()??n('fontSize'),h/3),color:color),textAlign:alignment);
      }
      return pw.Positioned(left:usable*part('x'),top:canvasHeight*part('y'),child:pw.Container(width:w,height:h,alignment:pw.Alignment.center,child:child));
    }
    pw.Widget canvas()=>pw.Container(width:usable,height:canvasHeight,child:pw.Stack(children:[for(final b in blocks)canvasBlock(b)]));
    if(canvasFullPage)doc.addPage(pw.Page(pageFormat:pageFormat,margin:pw.EdgeInsets.all(n('margin')),textDirection:pw.TextDirection.rtl,theme:pw.ThemeData.withFont(base:font),build:(_)=>canvas()));
    doc.addPage(pw.MultiPage(header:!canvasFullPage&&t['canvasRepeat']==true&&blocks.isNotEmpty?(_)=>canvas():null,pageFormat:""")
canvas_patch('lib/advanced_forms_export.dart',"pw.SizedBox(height:12),pw.Table(", """if(blocks.isNotEmpty&&!canvasFullPage&&t['canvasRepeat']!=true)canvas(),pw.SizedBox(height:12),pw.Table(""")
canvas_patch('lib/print_template_page.dart',"import 'print_template.dart';","import 'print_template.dart';\nimport 'print_media.dart';")
canvas_patch('lib/print_template_page.dart',"  List<Map<String,dynamic>> get fields=>", """  List<Map> get blocks=>(t['canvas'] as List).cast<Map>();
  int selected=-1;
  double? dragX,dragY;
  void addBlock(String kind,{ReportMedia? media}){
    if(blocks.length>=32)return;
    _edit((){
      blocks.add(<String,dynamic>{'kind':kind,'x':0,'y':0,'w':40,'h':30,if(kind=='text')'text':'نص جديد',if(kind=='table')'cells':<dynamic>[<String>['عنوان','عنوان'],<String>['','']],if(kind=='fraction')...{'numerator':'١','denominator':'٢'},if(media!=null)...{'rowId':AdvancedForms.maps(p['rows'])[media.row-1]['id'],'fieldId':PrintTemplate.fields({...p,'printTemplate':t})[media.column]['id']}});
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
  Future<void> chooseAttachment()async{
    final snapshot=AdvancedForms.copy({...p,'printTemplate':t});
    final media=ReportMedia.read(snapshot).where((m)=>m.kind=='file').toList();
    if(media.isEmpty){_edit(()=>error='أضف ملفاً في حقل مرفق ظاهر في السجلات أولاً');return;}
    final chosen=await showDialog<ReportMedia>(context:context,builder:(ctx)=>SimpleDialog(
      title:const Text('ربط مرفق من السجلات'),
      children:[for(final m in media)SimpleDialogOption(onPressed:()=>Navigator.pop(ctx,m),child:ListTile(leading:const Icon(Icons.attach_file),title:Text(m.name),subtitle:Text('سجل '+m.row.toString()+' • '+m.label)))]));
    if(chosen==null||!mounted||blocks.length>=32)return;
    _edit(()=>t['attachmentDetails']=true);
    addBlock('attachment',media:chosen);
  }
  Future<void> chooseField() async {
    final fields=PrintTemplate.fields({...p,'printTemplate':t}).where((f)=>!['image','file','attachment'].contains(f['type'])).toList();
    final rows=AdvancedForms.maps(p['rows']);
    if(fields.isEmpty||rows.isEmpty){_edit(()=>error='أضف سجلاً وحقلاً ظاهراً قبل ربط البيانات');return;}
    final row=await showDialog<Map>(context:context,builder:(ctx)=>SimpleDialog(title:const Text('اختر السجل'),children:[for(final r in rows)SimpleDialogOption(onPressed:()=>Navigator.pop(ctx,r),child:Text(r['id'].toString()))]));
    if(row==null||!mounted)return;
    final field=await showDialog<Map>(context:context,builder:(ctx)=>SimpleDialog(title:const Text('اختر الحقل'),children:[for(final f in fields)SimpleDialogOption(onPressed:()=>Navigator.pop(ctx,f),child:Text(f['label'].toString()))]));
    if(field==null||!mounted||blocks.length>=32)return;
    _edit((){
      blocks.add(<String,dynamic>{'kind':'field','x':0,'y':0,'w':40,'h':30,'rowId':row['id'],'fieldId':field['id']});
      selected=blocks.length-1;
    });
  }
  void moveLayer(int delta){
    final to=selected+delta;
    if(selected<0||selected>=blocks.length||to<0||to>=blocks.length)return;
    _edit((){final item=blocks.removeAt(selected);blocks.insert(to,item);selected=to;});
  }
  void duplicateLayer(){
    if(selected<0||selected>=blocks.length||blocks.length>=32)return;
    _edit((){
      final item=AdvancedForms.copy(blocks[selected]);
      item['x']=((item['x'] as int)+4).clamp(0,100-(item['w'] as int)).toInt();
      item['y']=((item['y'] as int)+4).clamp(0,100-(item['h'] as int)).toInt();
      blocks.insert(selected+1,item);selected++;
    });
  }
  String blockLabel(Map b)=>switch(b['kind']){'attachment'=>'مرفق مرتبط','image'=>'صورة','rectangle'=>'إطار','field'=>'حقل مرتبط','table'=>'جدول حر','fraction'=>'كسر رياضي',_=>b['text']?.toString()??'نص'};
  Future<void> editTable(Map b)async{
    final cells=(b['cells'] as List).map((r)=>List<String>.from(r as List)).toList();
    final result=await showDialog<List<List<String>>>(context:context,builder:(c)=>StatefulBuilder(builder:(c,refresh)=>AlertDialog(
      title:const Text('تحرير الجدول الحر'),
      content:SizedBox(width:420,child:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        Wrap(spacing:4,children:[
          TextButton(onPressed:cells.length<5?()=>refresh(()=>cells.add(List<String>.filled(cells.first.length,''))):null,child:const Text('+ صف')),
          TextButton(onPressed:cells.first.length<5?()=>refresh((){for(final row in cells){row.add('');}}):null,child:const Text('+ عمود')),
          TextButton(onPressed:cells.length>1?()=>refresh(()=>cells.removeLast()):null,child:const Text('− صف')),
          TextButton(onPressed:cells.first.length>1?()=>refresh((){for(final row in cells){row.removeLast();}}):null,child:const Text('− عمود')),
        ]),
        for(var i=0;i<cells.length;i++)for(var j=0;j<cells[i].length;j++)TextFormField(key:ValueKey('cell-$i-$j'),initialValue:cells[i][j],maxLength:80,decoration:InputDecoration(labelText:'الصف '+(i+1).toString()+' / العمود '+(j+1).toString()),onChanged:(v)=>cells[i][j]=v),
      ]))),
      actions:[TextButton(onPressed:()=>Navigator.pop(c),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,cells),child:const Text('اعتماد الجدول'))],
    )));
    if(result!=null&&mounted)_edit(()=>b['cells']=result);
  }
  Widget blockPreview(Map b){
    if(b['kind']=='image')return const Icon(Icons.image_outlined);
    if(b['kind']=='table')return LayoutBuilder(builder:(c,box){
      final rows=(b['cells'] as List).cast<List>();
      return Column(children:[for(final r in rows)Expanded(child:Row(children:[for(final v in r)Expanded(child:Container(decoration:BoxDecoration(border:Border.all(color:Theme.of(c).colorScheme.outline,width:.5)),alignment:Alignment.center,child:Text(v.toString(),style:const TextStyle(fontSize:9),maxLines:1,overflow:TextOverflow.ellipsis)))]))]);
    });
    if(b['kind']=='fraction')return Column(mainAxisSize:MainAxisSize.min,children:[Flexible(child:Text(b['numerator'].toString(),maxLines:1,overflow:TextOverflow.ellipsis)),const Divider(height:1),Flexible(child:Text(b['denominator'].toString(),maxLines:1,overflow:TextOverflow.ellipsis))]);
    return Text(blockLabel(b),maxLines:2,overflow:TextOverflow.ellipsis,textAlign:TextAlign.center);
  }
  Widget freeCanvas(){
    final chosen=selected>=0&&selected<blocks.length?blocks[selected]:null;
    final a3=p['paper']=='a3',wide=p['landscape']==true;
    final paperW=a3?841.89:595.28,paperH=a3?1190.55:841.89;
    final margin=(t['margin'] as int).toDouble();
    final printableWidth=(wide?paperH:paperW)-2*margin;
    final printableHeight=(wide?paperW:paperH)-2*margin;
    final designHeight=t['canvasFullPage']==true?printableHeight:(t['canvasHeight'] as int).toDouble();
    Widget coordinate(String k,String label,int min,int max){
      final b=chosen!;
      return ListTile(title:Text(label),trailing:Text(((b[k] as int)/100*(['x','w'].contains(k)?printableWidth:designHeight)*25.4/72).toStringAsFixed(1)+' مم'),subtitle:Slider(value:(b[k] as int).toDouble(),min:min.toDouble(),max:max.toDouble(),onChanged:max==min?null:(v)=>_edit(()=>b[k]=v.round())));
    }
    return Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Text('مساحة تصميم حرة — PDF / Word / Excel',style:Theme.of(context).textTheme.titleMedium),
      const Text('اسحب النصوص والصور والإطارات والحقول المرتبطة بالسجلات والجداول والكسور. التصدير يحافظ على مواضع العناصر حسب إمكانات PDF وWord وExcel؛ تكرار التصميم في كل صفحة متاح في PDF فقط.'),
      flag('canvasFullPage','تصميم صفحة مستقلة كاملة قبل التقرير'),
      if(t['canvasFullPage']!=true)...[number('canvasHeight','ارتفاع مساحة التصميم (نقطة)'),flag('canvasRepeat','تكرار التصميم أعلى جميع الصفحات')],
      if(t['canvasFullPage']==true)const Text('تسبق مساحة التصميم التقرير الأصلي. PDF وWord يستخدمان صفحة مستقلة، وExcel يضيف فاصل طباعة بعد مساحة التصميم.'),
      flag('canvasSnap','محاذاة على شبكة ٥٪'),
      flag('canvasRulers','إظهار المساطر بالملليمتر'),
      Text('مساحة قابلة للطباعة: '+(printableWidth*25.4/72).toStringAsFixed(1)+' × '+(designHeight*25.4/72).toStringAsFixed(1)+' مم'),
      LayoutBuilder(builder:(context,box){
        final ruler=t['canvasRulers']==true?24.0:0.0;
        final width=box.maxWidth-ruler;
        final height=width*designHeight/printableWidth;
        return Column(children:[
          if(ruler>0)Padding(padding:EdgeInsets.only(left:ruler),child:SizedBox(height:ruler,width:width,child:CustomPaint(painter:PrintRuler(points:printableWidth,horizontal:true,color:Theme.of(context).colorScheme.onSurfaceVariant)))),
          Row(crossAxisAlignment:CrossAxisAlignment.start,children:[
          if(ruler>0)SizedBox(width:ruler,height:height,child:CustomPaint(painter:PrintRuler(points:designHeight,horizontal:false,color:Theme.of(context).colorScheme.onSurfaceVariant))),
          SizedBox(width:width,height:height,child:Stack(clipBehavior:Clip.hardEdge,children:[
          Positioned.fill(child:DecoratedBox(decoration:BoxDecoration(border:Border.all(color:Theme.of(context).colorScheme.outline),color:Theme.of(context).colorScheme.surface))),
          if(t['canvasSnap']==true)...[
            for(var j=1;j<20;j++)Positioned(left:width*j/20,top:0,bottom:0,child:IgnorePointer(child:Container(width:0.5,color:Theme.of(context).dividerColor))),
            for(var j=1;j<20;j++)Positioned(top:height*j/20,left:0,right:0,child:IgnorePointer(child:Container(height:0.5,color:Theme.of(context).dividerColor))),
          ],
          for(var i=0;i<blocks.length;i++)Positioned(
            left:width*(blocks[i]['x'] as int)/100,top:height*(blocks[i]['y'] as int)/100,
            width:width*(blocks[i]['w'] as int)/100,height:height*(blocks[i]['h'] as int)/100,
            child:GestureDetector(
              onTap:()=>_edit(()=>selected=i),
              onPanStart:(_){final b=blocks[i];dragX=(b['x'] as int).toDouble();dragY=(b['y'] as int).toDouble();if(selected!=i)_edit(()=>selected=i);},
              onPanEnd:(_){
                dragX=null;dragY=null;
                if(t['canvasSnap']==true)_edit((){final b=blocks[i];for(final entry in {'x':'w','y':'h'}.entries){b[entry.key]=(((b[entry.key] as int)/5).round()*5).clamp(0,100-(b[entry.value] as int)).toInt();}});
              },
              onPanCancel:(){dragX=null;dragY=null;},
              onPanUpdate:(d){
                if(width<=0||height<=0)return;
                final b=blocks[i];
                dragX=((dragX??(b['x'] as int).toDouble())+d.delta.dx*100/width).clamp(0,100-(b['w'] as int)).toDouble();
                dragY=((dragY??(b['y'] as int).toDouble())+d.delta.dy*100/height).clamp(0,100-(b['h'] as int)).toDouble();
                final x=dragX!.round(),y=dragY!.round();
                if(x==b['x']&&y==b['y']&&selected==i)return;
                _edit((){selected=i;b['x']=x;b['y']=y;});
              },
              child:Container(decoration:BoxDecoration(color:Theme.of(context).colorScheme.secondaryContainer,border:Border.all(color:selected==i?Theme.of(context).colorScheme.primary:Theme.of(context).colorScheme.outline,width:selected==i?2:1)),alignment:Alignment.center,child:blockPreview(blocks[i])),
            ),
          ),
        ])),
          ]),
        ]);
      }),
      Wrap(spacing:8,children:[
        OutlinedButton.icon(onPressed:blocks.length>=32?null:()=>addBlock('text'),icon:const Icon(Icons.text_fields),label:const Text('نص')),
        OutlinedButton.icon(onPressed:blocks.length>=32?null:choosePicture,icon:const Icon(Icons.add_photo_alternate_outlined),label:const Text('صورة')),
        OutlinedButton.icon(onPressed:blocks.length>=32?null:chooseField,icon:const Icon(Icons.link),label:const Text('حقل بيانات')),
        OutlinedButton.icon(onPressed:blocks.length>=32?null:chooseAttachment,icon:const Icon(Icons.attach_file),label:const Text('مرفق مرتبط')),
        OutlinedButton.icon(onPressed:blocks.length>=32?null:()=>addBlock('rectangle'),icon:const Icon(Icons.crop_square),label:const Text('إطار')),
        OutlinedButton.icon(onPressed:blocks.length>=32?null:()=>addBlock('table'),icon:const Icon(Icons.table_chart_outlined),label:const Text('جدول حر')),
        OutlinedButton.icon(onPressed:blocks.length>=32?null:()=>addBlock('fraction'),icon:const Icon(Icons.functions),label:const Text('كسر رياضي')),
        if(chosen!=null)OutlinedButton.icon(onPressed:()=>_edit((){blocks.removeAt(selected);selected=-1;}),icon:const Icon(Icons.delete_outline),label:const Text('حذف العنصر')),
      ]),
      if(blocks.isNotEmpty)Wrap(spacing:6,runSpacing:6,children:[
        for(var i=0;i<blocks.length;i++)ChoiceChip(label:Text((i+1).toString()+' • '+blockLabel(blocks[i]),overflow:TextOverflow.ellipsis),selected:selected==i,onSelected:(_)=>_edit(()=>selected=i)),
      ]),
      if(chosen!=null)Wrap(spacing:6,children:[
        OutlinedButton.icon(onPressed:selected<blocks.length-1?()=>moveLayer(1):null,icon:const Icon(Icons.arrow_upward),label:const Text('إلى الأمام')),
        OutlinedButton.icon(onPressed:selected>0?()=>moveLayer(-1):null,icon:const Icon(Icons.arrow_downward),label:const Text('إلى الخلف')),
        OutlinedButton.icon(onPressed:blocks.length<32?duplicateLayer:null,icon:const Icon(Icons.copy),label:const Text('نسخ العنصر')),
      ]),
      if(chosen!=null)...[
        if(chosen['kind']=='attachment')const ListTile(leading:Icon(Icons.info_outline),title:Text('مرجع المرفق داخل الورقة'),subtitle:Text('يُطبع اسم الملف ومرجع السجل؛ لحفظ الملف الأصلي مع المستندات اختر تصدير حزمة التقرير والمرفقات.')),
        if(chosen['kind']=='text')TextFormField(key:ObjectKey(chosen),initialValue:chosen['text'] as String,maxLength:100,onChanged:(v)=>_edit(()=>chosen['text']=v)),
        if(chosen['kind']=='table')FilledButton.tonalIcon(onPressed:()=>editTable(chosen),icon:const Icon(Icons.table_chart),label:const Text('تحرير خلايا الجدول')),
        if(chosen['kind']=='fraction')...[
          TextFormField(key:ValueKey('numerator-$selected'),initialValue:chosen['numerator'] as String,maxLength:40,decoration:const InputDecoration(labelText:'البسط'),onChanged:(v)=>_edit(()=>chosen['numerator']=v)),
          TextFormField(key:ValueKey('denominator-$selected'),initialValue:chosen['denominator'] as String,maxLength:40,decoration:const InputDecoration(labelText:'المقام'),onChanged:(v)=>_edit(()=>chosen['denominator']=v)),
          Wrap(spacing:4,children:[for(final symbol in ['×','÷','+','−','√','²','³','π','≤','≥','≠','٪'])ActionChip(label:Text(symbol),onPressed:(){final old=chosen['numerator'] as String;if(old.length<40)_edit(()=>chosen['numerator']=old+symbol);})]),
        ],
        DropdownButtonFormField<String>(key:ValueKey('align-'+selected.toString()),initialValue:(chosen['align'] as String?)??'center',decoration:const InputDecoration(labelText:'محاذاة النص'),items:const [DropdownMenuItem(value:'right',child:Text('يمين')),DropdownMenuItem(value:'center',child:Text('وسط')),DropdownMenuItem(value:'left',child:Text('يسار'))],onChanged:(v){if(v!=null)_edit(()=>chosen['align']=v);}),
        ListTile(title:const Text('حجم خط العنصر'),subtitle:Slider(value:((chosen['fontSize'] as int?)??10).toDouble(),min:8,max:32,divisions:24,onChanged:(v)=>_edit(()=>chosen['fontSize']=v.round()))),
        if(chosen['kind']=='rectangle')ListTile(title:const Text('سمك الإطار'),subtitle:Slider(value:((chosen['border'] as int?)??1).toDouble(),min:1,max:4,divisions:3,onChanged:(v)=>_edit(()=>chosen['border']=v.round()))),
        Wrap(spacing:8,children:[for(final value in ['#222222','#2563EB','#15803D','#B91C1C','#7E22CE','#FFFFFF'])ChoiceChip(label:CircleAvatar(radius:9,backgroundColor:Color(0xff000000|int.parse(value.substring(1),radix:16))),selected:chosen['color']==value,onSelected:(_)=>_edit(()=>chosen['color']=value))]),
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
 t['canvasRepeat']=true;
 t['canvasSnap']=true;
 t['canvas']=[{'kind':'text','x':5,'y':5,'w':60,'h':30,'text':'عنوان حر'},{'kind':'image','x':65,'y':5,'w':30,'h':80,'rowId':(p['rows'] as List).first['id'],'fieldId':(p['fields'] as List).first['id']}];
 AdvancedForms.validatePage(p);
 (t['canvas'] as List).insert(0,{'kind':'rectangle','x':0,'y':0,'w':100,'h':100});
 (t['canvas'] as List).add({'kind':'field','x':0,'y':0,'w':50,'h':20,'rowId':(p['rows'] as List).first['id'],'fieldId':(p['fields'] as List).first['id']});
 AdvancedForms.validatePage(p);
 final restored=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));
 final restoredPage=(restored['pages'] as List).single as Map;
 expect((restoredPage['printTemplate'] as Map)['canvas'],t['canvas']);
 final pdf=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(pdf.take(4).toList()),'%PDF');
 t['canvasFullPage']=true;
 final cover=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(cover.take(4).toList()),'%PDF');
 expect(cover.length,greaterThan(0));
 (t['canvas'] as List).first['w']=101;
 expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
print('Studio: bounded positioned PDF header canvas integrated with actual exporter.')


# Native Office canvas: Word VML shapes and Excel DrawingML objects preserve
# normalized coordinates, z-order, data binding and original editable tables.
# Repetition of the free canvas is PDF-only; Office places it once.
canvas_patch('lib/advanced_forms_export.dart',"  static Uint8List word(Map p){", """  static String canvasText(Map p,Map block){
    if(block['kind']=='text')return block['text'] as String;
    if(block['kind']=='fraction')return (block['numerator'] as String)+' / '+(block['denominator'] as String);
    if(block['kind']=='attachment')return ReportMedia.attachmentText(p,PrintTemplate.read(p),block);
    final rows=AdvancedForms.maps(p['rows']).where((r)=>r['id']==block['rowId']);
    final fields=PrintTemplate.fields(p).where((f)=>f['id']==block['fieldId']&&!['image','file','attachment'].contains(f['type']));
    if(rows.isEmpty||fields.isEmpty)return 'الحقل غير متاح';
    final values=rows.first['values'] as Map,all=AdvancedForms.maps(p['fields']);
    return AdvancedForms.visible(fields.first,values,all)?AdvancedForms.display(AdvancedForms.value(fields.first,values,all)):'الحقل غير متاح';
  }
  static int canvasImageIndex(Map p,Map block,List<({ReportMedia media,Uint8List png})> pics){
    final ri=AdvancedForms.maps(p['rows']).indexWhere((r)=>r['id']==block['rowId']);
    final ci=PrintTemplate.fields(p).indexWhere((f)=>f['id']==block['fieldId']);
    return ri<0||ci<0?-1:pics.indexWhere((item)=>item.media.row==ri+1&&item.media.column==ci);
  }
  static String canvasColor(Map t,Map b)=>(b['color'] as String? ?? t['bodyColor'] as String).substring(1).toUpperCase();
  static String canvasAlignment(Map b)=>['left','right','center'].contains(b['align'])?b['align'] as String:'center';
  static Uint8List word(Map p){""")
canvas_patch('lib/advanced_forms_export.dart',"    final body=StringBuffer();body.write(para", """    String wordCanvas(){
      final blocks=(t['canvas'] as List).cast<Map>();
      if(blocks.isEmpty)return '';
      final full=t['canvasFullPage']==true;
      final height=full?((wide?w:h)-2*margin-480)/20:(t['canvasHeight'] as int).toDouble(),width=available/20;
      final out=StringBuffer('<w:p><w:pPr><w:spacing w:after="0" w:before="0" w:line="${(height*20).round()}" w:lineRule="exact"/></w:pPr>');
      for(var i=0;i<blocks.length;i++){
        final b=blocks[i],id=1000+i;
        double part(String k)=>(b[k] as int)/100;
        final x=width*part('x'),y=height*part('y'),w=width*part('w'),h=height*part('h');
        final color=canvasColor(t,b),rect=b['kind']=='rectangle';
        final pic=b['kind']=='image'?canvasImageIndex(p,b,pics):-1;
        final style='position:absolute;margin-left:${x.toStringAsFixed(2)}pt;margin-top:${y.toStringAsFixed(2)}pt;width:${w.toStringAsFixed(2)}pt;height:${h.toStringAsFixed(2)}pt;z-index:${i+1};mso-position-horizontal-relative:margin;mso-position-vertical-relative:text';
        out.write('<w:r><w:pict><v:rect xmlns:v="urn:schemas-microsoft-com:vml" id="Canvas$id" style="$style" filled="f" stroked="${rect?'t':'f'}" strokecolor="#$color" strokeweight="${b['border']??1}pt">');
        if(pic>=0){
          mediaFiles['word/media/canvas$id.png']=pics[pic].png;
          imageRels.write('<Relationship Id="rId$id" Type="$_office/image" Target="media/canvas$id.png"/>');
          out.write('<v:imagedata r:id="rId$id"/>');
        }else if(b['kind']=='table'){
          final cells=(b['cells'] as List).cast<List>();
          final rowHeight=(h*20/cells.length).floor(),cw=(w*20/cells.first.length).floor();
          out.write('<v:textbox inset="0,0,0,0"><w:txbxContent><w:tbl><w:tblPr><w:tblW w:w="${(w*20).floor()}" w:type="dxa"/><w:tblBorders>$borders</w:tblBorders><w:tblLayout w:type="fixed"/></w:tblPr><w:tblGrid>${List.filled(cells.first.length,'<w:gridCol w:w="$cw"/>').join()}</w:tblGrid>');
          for(final row in cells){out.write('<w:tr><w:trPr><w:trHeight w:val="$rowHeight" w:hRule="exact"/></w:trPr>');for(final v in row){out.write('<w:tc><w:tcPr><w:tcW w:w="$cw" w:type="dxa"/></w:tcPr><w:p><w:pPr><w:bidi/><w:jc w:val="${canvasAlignment(b)}"/></w:pPr>${run(v as String,(b['fontSize'] as int?)??t['fontSize'] as int,color)}</w:p></w:tc>');}out.write('</w:tr>');}
          out.write('</w:tbl><w:p/></w:txbxContent></v:textbox>');
        }else if(b['kind']=='fraction'){
          out.write('<v:textbox inset="0,0,0,0"><w:txbxContent><w:p><w:pPr><w:jc w:val="center"/></w:pPr><m:oMath xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:f><m:num><m:r><m:t>${xml(b['numerator'] as String)}</m:t></m:r></m:num><m:den><m:r><m:t>${xml(b['denominator'] as String)}</m:t></m:r></m:den></m:f></m:oMath></w:p></w:txbxContent></v:textbox>');
        }else if(!rect){
          final content=b['kind']=='image'?'الصورة غير متاحة':canvasText(p,b);
          out.write('<v:textbox inset="0,0,0,0"><w:txbxContent><w:p><w:pPr><w:bidi/><w:jc w:val="${canvasAlignment(b)}"/></w:pPr>${run(content,(b['fontSize'] as int?)??t['fontSize'] as int,color)}</w:p></w:txbxContent></v:textbox>');
        }
        out.write('</v:rect></w:pict></w:r>');
      }
      return (out..write('</w:p>')).toString();
    }
    final body=StringBuffer();body.write(wordCanvas());if(t['canvasFullPage']==true&&(t['canvas'] as List).isNotEmpty)body.write('<w:p><w:r><w:br w:type="page"/></w:r></w:p>');body.write(para""")
# The reserved first Excel row is independent of the editable data table.
# Existing image anchors and merged heading rows are shifted using header.
canvas_patch('lib/advanced_forms_export.dart',"final rows=[[ '${p['heading']}'],if(t['subtitle']!='') ['${t['subtitle']}'],...table(p)];final header=t['subtitle']==''?1:2;", """final blocks=(t['canvas'] as List).cast<Map>();
    final full=t['canvasFullPage']==true&&blocks.isNotEmpty;
    final canvasHeight=full?(p['landscape']==true?(p['paper']=='a3'?841.89:595.28):(p['paper']=='a3'?1190.55:841.89))-2*(t['margin'] as int)-24:(t['canvasHeight'] as int).toDouble();
    final reserve=blocks.isEmpty?0:full?(canvasHeight/280).ceil():1;
    final rows=[for(var i=0;i<reserve;i++)<String>[],[ '${p['heading']}'],if(t['subtitle']!='') ['${t['subtitle']}'],...table(p)];final header=(t['subtitle']==''?1:2)+reserve;""")
canvas_patch('lib/advanced_forms_export.dart',"${i<header?(t['headingSize'] as int)+8:math.max((t['rowHeight'] as int).toDouble(),heights[i]??0.0)}","${i<reserve?canvasHeight/reserve:i<header?(t['headingSize'] as int)+8:math.max((t['rowHeight'] as int).toDouble(),heights[i]??0.0)}")
canvas_patch('lib/advanced_forms_export.dart',"    if(pics.isNotEmpty){mediaFiles['xl/drawings/drawing1.xml']", """    final sheetWidth=widths.fold<int>(0,(a,b)=>a+b)*31.5;
    final expanded=<Map>[];
    for(final b in blocks){
      if(b['kind']=='table'){
        final cells=(b['cells'] as List).cast<List>(),nr=cells.length,nc=cells.first.length;
        final x=b['x'] as int,y=b['y'] as int,w=b['w'] as int,h=b['h'] as int;
        for(var ri=0;ri<nr;ri++){for(var ci=0;ci<nc;ci++){
          final l=x+w*ci/nc,top=y+h*ri/nr,right=x+w*(ci+1)/nc,bottom=y+h*(ri+1)/nr;
          expanded.add({...b,'kind':'tableCell','x':l,'y':top,'w':right-l,'h':bottom-top,'text':cells[ri][ci]});
        }}
      }else if(b['kind']=='fraction'){
        final x=b['x'] as int,y=b['y'] as int,w=b['w'] as int,h=b['h'] as int;
        expanded.add({...b,'kind':'text','text':b['numerator'],'h':h/2});
        expanded.add({...b,'kind':'rectangle','x':x,'y':y+h/2,'w':w,'h':0.2});
        expanded.add({...b,'kind':'text','text':b['denominator'],'y':y+h/2,'h':h/2});
      }else{expanded.add(b);}
    }
    for(var i=0;i<expanded.length;i++){
      final b=expanded[i],id=1000+i;
      double part(String k)=>(b[k] as num)/100;
      final x=(sheetWidth*part('x')*12700).round(),y=(canvasHeight*part('y')*12700).round();
      final cx=(sheetWidth*part('w')*12700).round(),cy=(canvasHeight*part('h')*12700).round();
      final color=canvasColor(t,b),rect=b['kind']=='rectangle';
      final pic=b['kind']=='image'?canvasImageIndex(p,b,pics):-1;
      anchors.write('<xdr:oneCellAnchor><xdr:from><xdr:col>0</xdr:col><xdr:colOff>$x</xdr:colOff><xdr:row>0</xdr:row><xdr:rowOff>$y</xdr:rowOff></xdr:from><xdr:ext cx="$cx" cy="$cy"/>');
      if(pic>=0){
        mediaFiles['xl/media/canvas$id.png']=pics[pic].png;
        imageRels.write('<Relationship Id="rId$id" Type="$_office/image" Target="../media/canvas$id.png"/>');
        anchors.write('<xdr:pic><xdr:nvPicPr><xdr:cNvPr id="$id" name="Canvas $id"/><xdr:cNvPicPr/></xdr:nvPicPr><xdr:blipFill><a:blip r:embed="rId$id"/><a:stretch><a:fillRect/></a:stretch></xdr:blipFill><xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$cx" cy="$cy"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></xdr:spPr></xdr:pic>');
      }else{
        final alignment=switch(canvasAlignment(b)){'left'=>'l','right'=>'r',_=>'ctr'};
        final content=b['kind']=='image'?'الصورة غير متاحة':rect?'':b['kind']=='tableCell'?b['text'] as String:canvasText(p,b);
        final line=rect||b['kind']=='tableCell'?'<a:ln w="${((b['border'] as int?)??1)*12700}"><a:solidFill><a:srgbClr val="$color"/></a:solidFill></a:ln>':'<a:ln><a:noFill/></a:ln>';
        anchors.write('<xdr:sp><xdr:nvSpPr><xdr:cNvPr id="$id" name="Canvas $id"/><xdr:cNvSpPr txBox="${rect?0:1}"/></xdr:nvSpPr><xdr:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="$cx" cy="$cy"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/>$line</xdr:spPr><xdr:txBody><a:bodyPr wrap="square" anchor="ctr"/><a:lstStyle/><a:p><a:pPr algn="$alignment" rtl="1"/><a:r><a:rPr lang="ar-IQ" sz="${((b['fontSize'] as int?)??t['fontSize'] as int)*100}"><a:solidFill><a:srgbClr val="$color"/></a:solidFill><a:latin typeface="${xml(t['font'] as String)}"/><a:cs typeface="${xml(t['font'] as String)}"/></a:rPr><a:t>${xml(content)}</a:t></a:r></a:p></xdr:txBody></xdr:sp>');
      }
      anchors.write('<xdr:clientData/></xdr:oneCellAnchor>');
    }
    if(anchors.isNotEmpty){mediaFiles['xl/drawings/drawing1.xml']""")
canvas_patch('lib/advanced_forms_export.dart',"widths.length<2?'':'<mergeCells count=\"$header\">${[for(var i=1;i<=header;i++)","widths.length<2?'':'<mergeCells count=\"${header-reserve}\">${[for(var i=1+reserve;i<=header;i++)")
canvas_patch('lib/advanced_forms_export.dart',"${pics.isEmpty?'':'<Default Extension=\"png\"","${anchors.isEmpty?'':'<Default Extension=\"png\"")
canvas_patch('lib/advanced_forms_export.dart',"${pics.isEmpty?'':'<drawing r:id=\"rId1\"/>'}","${anchors.isEmpty?'':'<drawing r:id=\"rId1\"/>'}")
# The initial canvas patch already supplies the current Office-aware title and description.
canvas_patch('lib/print_template_page.dart',"تكرار التصميم أعلى جميع الصفحات","تكرار التصميم أعلى جميع صفحات PDF")
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'", """ test('Office canvas writes positioned text, frames and images while keeping editable table',(){
 final p=mediaPage();
 final t=p['printTemplate'] as Map;
 t['canvasHeight']=100;
 t['canvas']=[{'kind':'rectangle','x':0,'y':0,'w':100,'h':100,'color':'#2563EB'},{'kind':'text','x':5,'y':10,'w':50,'h':30,'text':'عنوان حر','fontSize':14},{'kind':'image','x':60,'y':15,'w':30,'h':70,'rowId':'row_001','fieldId':'photo'}];
 final word=ZipDecoder().decodeBytes(AdvancedFormsExport.word(p));
 final excel=ZipDecoder().decodeBytes(AdvancedFormsExport.excel(p));
 for(final a in [word,excel]){
   for(final f in a.files.where((f)=>f.name.endsWith('.xml')||f.name.endsWith('.rels'))){XmlDocument.parse(utf8.decode(f.content as List<int>));}
   expect(a.files.any((f)=>f.name.endsWith('canvas1002.png')),isTrue);
 }
 final w=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
 expect(w.descendants.whereType<XmlElement>().where((e)=>e.name.local=='rect').length,3);
 expect(w.descendants.whereType<XmlElement>().where((e)=>e.name.local=='tbl').length,1);
 expect(w.innerText,contains('عنوان حر'));
 final x=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/drawings/drawing1.xml').content as List<int>));
 expect(x.descendants.whereType<XmlElement>().where((e)=>e.name.local=='sp').length,2);
 expect(x.innerText,contains('عنوان حر'));
 final sheet=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/worksheets/sheet1.xml').content as List<int>));
 expect(sheet.descendants.whereType<XmlElement>().firstWhere((e)=>e.name.local=='row').getAttribute('ht'),'100.0');
 });
 test('old profiles do not embed images silently'""")
print('Studio: real Office canvas and structural export tests integrated.')


# Navigation cleanup across all eight workspaces. Keep stable route identifiers
# and native editor contracts; remove only redundant manager launch surfaces.
# Function editors and preview execution must not be presented as the same thing.
def nav_edit(name, fn):
    f=root/name
    old=f.read_text(encoding='utf-8')
    new=fn(old)
    assert new!=old, 'Navigation cleanup produced no change: '+name
    f.write_text(new,encoding='utf-8')
def nav_once(src,before,after):
    assert src.count(before)==1,'Navigation anchor '+before[:100]
    return src.replace(before,after,1)

def functional_nav(src):
    src=nav_once(src,"import 'native_actions.dart';","import 'tool_workbench.dart';")
    src=nav_once(src,"import 'native_preview/native_section.dart';","")
    src=nav_once(src,"  bool get dark=>Theme.of(context).brightness==Brightness.dark;\n","")
    start=src.index('  Future<void> openNative(String? tool)async{')
    end=src.index('  Widget entry(',start)
    src=src[:start]+"""  Future<void> specialized(String id)async{
    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>ToolWorkbench(scope:scope,id:id,initial:controlCopy(draft),sections:sections,repo:widget.repo,branch:widget.branch,appearance:widget.appearance,showDisplay:false)));
    if(result!=null&&mounted)setState((){draft..clear()..addAll(result);});
  }
"""+src[end:]
    src=nav_once(src,"    final actions=NativeActions.targets.entries.where((e)=>e.key.startsWith('$scope/')&&NativeActions.enabled(e.key,draft));\n","")
    src=nav_once(src,"      if(scope=='schedule')entry(Icons.calculate,'إعداد تجربة توزيع الحصص','المتطلبات والتأهيل والقيود والأولوية؛ تشغيل المحرك وحفظ المدخلات',laboratory),","""      if(scope=='schedule')entry(Icons.calculate,'مختبر توزيع الحصص','مدخل واحد للمتطلبات والتأهيل والقيود والتوزيع وحفظ معاملات التجربة',laboratory),
      if(scope=='schedule')entry(Icons.fact_check_outlined,'مدقق التعارضات','اختبار التعارضات بالمحرك الأصلي ونتائج التدقيق، دون تكرار شاشة التوزيع',()=>specialized('6')),""")
    src=nav_once(src,"'تحرير أوقات الحصص والتنبيه'","'محرر أوقات الجرس واختباره'")
    src=nav_once(src,"      if(scope=='records')entry(Icons.calculate,", """      if(scope=='khattati')entry(Icons.manage_search,'قواعد البحث في الخطط','حقول البحث والمطابقة والتطبيع',()=>specialized('search')),
      if(scope=='questions')entry(Icons.edit_calendar,'قواعد إعداد الخطط','معاملات إنشاء الخطة وتوزيع المواضيع',()=>specialized('plans')),
      if(scope=='records')entry(Icons.calculate,""")
    start=src.index("      const Divider(),Text('تشغيل واختبار الأدوات الأصلية'")
    end=src.index("    ]),bottomNavigationBar:",start)
    src=src[:start]+"""      const Divider(),
      const Text('هذه الصفحة مخصصة للتحرير. فتح الشاشات الأصلية والأدوات التجريبية الأخرى يكون من معاينة القسم، وليس من بطاقات تشغيل مكررة هنا.'),
"""+src[end:]
    src=nav_once(src,"التشغيل أدناه تجربة معزولة، وليس تحكماً بتلك القواعد.","استخدم معاينة القسم للاختبار؛ لا نعرض أدوات تشغيل متكررة باسم محررات.")
    return src
nav_edit('lib/functional_workbench.dart',functional_nav)

def tool_nav(src):
    src=nav_once(src,"this.appearance=const {}});","this.appearance=const {},this.showDisplay=true});")
    src=nav_once(src,"  final String scope,id,repo,branch;","  final String scope,id,repo,branch;\n  final bool showDisplay;")
    src=nav_once(src,"StudioActionCard(title:'إعداد بيانات تجربة التوزيع',icon:Icons.calculate,accent:studioPalette[1],onTap:distribution),","")
    src=nav_once(src,"if(native)StudioActionCard(title:'فتح الأداة الأصلية'","if(native&&route!='schedule/7')StudioActionCard(title:'فتح الأداة الأصلية'")
    src=nav_once(src,"StudioActionCard(title:'خصائص عرض هذه الأداة فقط'","if(widget.showDisplay)StudioActionCard(title:'خصائص عرض هذه الأداة فقط'")
    return src
nav_edit('lib/tool_workbench.dart',tool_nav)

# One route catalog for native execution. Preserve aliases for stored links
# but don't present aliases, home routes or the same engine twice in the menu.
def actions_nav(src):
    return nav_once(src,"  static const local = <String,String>{","""  static List<String> distinctShortcuts(String scope,Map<String,dynamic> settings){
    if(scope=='schedule'||scope=='notifications'||settings['native']==false)return const [];
    final seen=<String>{},result=<String>[];
    for(final id in targets.keys){
      if(!id.startsWith('$scope/')||!enabled(id,settings))continue;
      final destination=resolve(id);
      if(['lists/0','khattati/home','records/4'].contains(destination))continue;
      final canonical=destination=='lists/3:0'?'lists/1:1':destination;
      if(seen.add(canonical))result.add(id);
    }
    return result;
  }
  static const local = <String,String>{""")
nav_edit('lib/native_actions.dart',actions_nav)

def section_nav(src):
    # Keep all display properties and registered actions accessible via their
    # single editor and a single native launcher, not a card per registry entry.
    start=src.index('  Widget tools(Map<String,dynamic> settings) {')
    end=src.index('  @override\n  Widget build(BuildContext context)',start)
    src=src[:start]+"""  Widget tools(Map<String,dynamic> settings) {
    final shortcuts=NativeActions.distinctShortcuts(scope,settings);
    if(shortcuts.isEmpty)return const SizedBox.shrink();
    return StudioActionCard(key:const ValueKey('native-shortcut-picker'),title:'فتح أداة أصلية مباشرة',subtitle:'اختر وجهة مختلفة من قائمة واحدة',icon:Icons.route_outlined,accent:studioAccent(scope),onTap:()async{
      final id=await showDialog<String>(context:context,builder:(c)=>SimpleDialog(title:const Text('اختر الأداة الأصلية'),children:[for(final action in shortcuts)SimpleDialogOption(onPressed:()=>Navigator.pop(c,action),child:Text(NativeActions.targets[action]!))]));
      if(id!=null&&mounted)openNative(id.split('/').last);
    });
  }
"""+src[end:]
    src=nav_once(src,"openFunctional:functionalWorkbench,initial:values","initial:values")
    src=nav_once(src,"            if(scope=='schedule'||scope=='khattati')StudioTile(title:'القواعد',icon:Icons.rule,accent:studioPalette[1],onTap:editRules),\n","")
    src=nav_once(src,"StudioTile(title:'الأدوات',icon:Icons.account_tree_outlined","StudioTile(title:'خصائص الأدوات',icon:Icons.account_tree_outlined")
    src=nav_once(src,"subtitle:'إعداد المحركات والمحتوى واختبار الأثر'","subtitle:'محررات القواعد والإعدادات الفعلية'")
    src=nav_once(src,"if(settings['native']!=false)StudioActionCard(key:const ValueKey('native-section-preview')","if(settings['native']!=false&&(!widget.allowEditing||!['schedule','notifications'].contains(scope)))StudioActionCard(key:const ValueKey('native-section-preview')")
    src=nav_once(src,"title:scope=='schedule'||scope=='notifications'?'تجربة المحرك والأدوات الأصلية':'فتح شاشات القسم الأصلية'","title:scope=='schedule'||scope=='notifications'?'اختبار المحرك المحلي':'معاينة القسم الأصلي'")
    # Route inventory remains comprehensive for auditing; display-only items
    # open the single field editor instead of another generic workbench.
    src=nav_once(src,"if(entry.display&&widget.allowEditing){await editOneTool(entry.id);}","""if(entry.display&&widget.allowEditing){
      if(ToolWorkbench.specialized(entry.scope,entry.id)&&!['schedule/13','schedule/7'].contains(entry.key)){await editOneTool(entry.id);}
      else if(['schedule/13','schedule/7','notifications/1'].contains(entry.key)){await functionalWorkbench();}
      else{await editTools(entry.id);}
    }""")
    return src
nav_edit('lib/section_preview.dart',section_nav)

def studio_nav(src):
    src=nav_once(src,"openFunctional:functionalWorkbench,initial:scope=='library'","initial:scope=='library'")
    # These are already the exact same editors inside FunctionalWorkbench.
    lines=src.splitlines(keepends=True)
    labels=['إدارة محتويات الخطط','قيود التوزيع الفعلية','قواعد الجدولة والطباعة']
    for label in labels:
        assert sum(label in l for l in lines)==1,'Studio duplicated rule anchor '+label
    src=''.join(l for l in lines if not any(label in l for label in labels))
    src=nav_once(src,",if(scope=='library')FilledButton.icon(onPressed:()=>Navigator.of(context).push(MaterialPageRoute<void>(builder:(_)=>CatalogEditor(repo:widget.repo,branch:widget.branch,token:widget.token))),icon:const Icon(Icons.menu_book_outlined),label:const Text('إدارة المراحل والصفوف والكتب'))","")
    return src
nav_edit('lib/studio.dart',studio_nav)

# Keep the old visibility regression, but test the canonical controls screen
# rather than requiring a redundant fake native tool tile in SectionPreview.
def visibility_test(src):
    src=nav_once(src,"import '../lib/section_preview.dart';","import '../lib/section_preview.dart';\nimport '../lib/section_control.dart';")
    src=nav_once(src,"    expect(find.text('جدول تجريبي'),findsOneWidget);","""    expect(find.byKey(const ValueKey('native-section-preview')),findsOneWidget);
    expect(find.byKey(const ValueKey('native-shortcut-picker')),findsNothing);
    await tester.pumpWidget(MaterialApp(home:SectionControlEditor(scope:'schedule',initial:{'1':{'label':'جدول تجريبي'},'2':{'enabled':false}},initialId:'1',singleTool:true)));
    expect(find.widgetWithText(TextFormField,'جدول تجريبي'),findsOneWidget);""")
    return src
nav_edit('test/section_preview_test.dart',visibility_test)
(root/'test/unique_workspace_navigation_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../lib/functional_workbench.dart';
import '../lib/function_config.dart';
import '../lib/native_actions.dart';
import '../lib/studio_cards.dart';
import '../lib/native_preview/schedule_lab.dart';
import '../lib/tool_workbench.dart';

void main(){
  test('native shortcut menus preserve unique registered destinations',(){
    for(final scope in FunctionConfig.registry.keys){
      final keys=NativeActions.distinctShortcuts(scope,{});
      expect(keys.toSet().length,keys.length);
      final destinations=keys.map(NativeActions.resolve).toSet();
      expect(destinations.length,keys.length);
      expect(keys.every((id)=>NativeActions.enabled(id,{})),true);
      expect(NativeActions.distinctShortcuts(scope,{'native':false}),isEmpty);
    }
    expect(NativeActions.distinctShortcuts('schedule',{}),isEmpty);
    expect(NativeActions.distinctShortcuts('notifications',{}),isEmpty);
    expect(NativeActions.distinctShortcuts('lists',{}),isNot(contains('lists/3:0')));
    expect(NativeActions.distinctShortcuts('lists',{'functions':{'1:0':{'enabled':false}}}),isNot(contains('lists/1:0')));
  });
  for(final scope in FunctionConfig.registry.keys){
    testWidgets('functional workspace has unique editors, no duplicate launch cards: $scope',(t)async{
      t.view.devicePixelRatio=1;t.view.physicalSize=const Size(400,1800);
      addTearDown(t.view.resetPhysicalSize);addTearDown(t.view.resetDevicePixelRatio);
      await t.pumpWidget(MaterialApp(home:FunctionalWorkbench(scope:scope,initial:const {},sections:const {})));
      expect(find.text('فتح القسم الأصلي بالمسودة الحالية'),findsNothing);
      expect(find.text('تشغيل واختبار الأدوات الأصلية'),findsNothing);
      expect(find.textContaining('مسار تشغيل مسجل'),findsNothing);
      final cards=t.widgetList<StudioActionCard>(find.byType(StudioActionCard)).map((c)=>c.title).toList();
      expect(cards.toSet().length,cards.length);
      if(scope=='schedule'){
        expect(find.text('مختبر توزيع الحصص'),findsOneWidget);
        expect(find.text('مدقق التعارضات'),findsOneWidget);
        await t.tap(find.text('مدقق التعارضات'));await t.pumpAndSettle();
        expect(find.byType(ToolWorkbench),findsOneWidget);
        expect(find.text('فحص التعارضات'),findsOneWidget);
        expect(find.byType(ScheduleLab),findsNothing);
        await t.pageBack();await t.pumpAndSettle();
        await t.tap(find.text('مختبر توزيع الحصص'));await t.pumpAndSettle();
        expect(find.byType(ScheduleLab),findsOneWidget);
        expect(find.text('فحص التعارضات'),findsNothing);
      }
      expect(t.takeException(),isNull);
    });
  }
}
""",encoding='utf-8')
print('Studio: duplicate manager launch surfaces consolidated across eight workspaces; stable routes preserved.')


# Real, bounded multi-grade scenario contract for the native timetable engine.
# The original simple lab remains a backwards-compatible preset, not another
# copy of the advanced editor. All added data is local and isolated.
(root/'lib/native_preview/schedule_scenario.dart').write_text("""import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import '../schedule_rules.dart';
import 'jadwali/services/auto_scheduler_service.dart';
import 'jadwali/services/conflict_detection_service.dart';

class ScheduleScenario {
  static const weekdays=['الأحد','الاثنين','الثلاثاء','الأربعاء','الخميس','الجمعة','السبت'];
  static const grades=['الأول','الثاني','الثالث','الرابع','الخامس','السادس'];
  static Map<String,dynamic> sample()=>copy({'days':[1,2,3,4,5],
    'sections':[{'id':1,'grade':1,'name':'أ','cap':6}],
    'subjects':[{'id':1,'name':'الرياضيات','priority':2},{'id':2,'name':'اللغة العربية','priority':1}],
    'teachers':[{'id':1,'name':'معلم الرياضيات','weekly':30,'daily':6,'consecutive':4},{'id':2,'name':'معلم العربية','weekly':30,'daily':6,'consecutive':4}],
    'requirements':[{'section':1,'subject':1,'count':5,'repeat':false},{'section':1,'subject':2,'count':5,'repeat':false}],
    'qualifications':[{'teacher':1,'subject':1,'grade':1},{'teacher':2,'subject':2,'grade':1}],
    'subjectBlocks':<dynamic>[],'teacherBlocks':<dynamic>[],'nonTeaching':<dynamic>[]});
  static List<Map<String,dynamic>> rows(Map m,String key)=>(m[key] as List).cast<Map<String,dynamic>>();
  static Map<String,dynamic> copy(Map m)=>Map<String,dynamic>.from(jsonDecode(jsonEncode(m)) as Map);
  static Never fail(String reason)=>throw FormatException(reason);
  static Map<String,dynamic> validate(Object? raw){
    if(raw is! Map)fail('سيناريو غير صالح');
    final m=copy(raw);
    const limits={'sections':12,'subjects':18,'teachers':30,'requirements':200,'qualifications':540,'subjectBlocks':126,'teacherBlocks':500,'nonTeaching':7};
    if(m.keys.any((k)=>k!='days'&&!limits.containsKey(k)))fail('حقل سيناريو غير معروف');
    int number(Object? value,int min,int max){if(value is! int||value<min||value>max)fail('عدد أو معرف خارج الحدود');return value;}
    void label(Object? value){if(value is! String||value.trim().isEmpty||value.length>60)fail('اسم غير صالح');}
    final days=m['days'];
    if(days is! List||days.isEmpty||days.length>7||days.toSet().length!=days.length)fail('حدد أيام الدوام');
    for(final d in days)number(d,1,7);
    final ids=<String,Set<int>>{};
    for(final e in limits.entries){
      final list=m[e.key];
      if(list is! List||list.length>e.value||list.any((x)=>x is! Map<String,dynamic>))fail('جدول سيناريو غير صالح: '+e.key);
      final seen=<String>{};
      final rowIds=<int>{};
      for(final row in rows(m,e.key)){
        final allowed=switch(e.key){
          'sections'=>['id','grade','name','cap'],
          'subjects'=>['id','name','priority'],
          'teachers'=>['id','name','weekly','daily','consecutive'],
          'requirements'=>['section','subject','count','repeat'],
          'qualifications'=>['teacher','subject','grade'],
          'subjectBlocks'=>['subject','slot'],
          'teacherBlocks'=>['teacher','day','slot'],
          _=>['slot']};
        if(row.length!=allowed.length||row.keys.any((k)=>!allowed.contains(k)))fail('حقول غير صالحة: '+e.key);
        if(row.containsKey('id')){
          final id=number(row['id'],1,1000000);
          if(!rowIds.add(id))fail('معرف مكرر');
          label(row['name']);
        }
        switch(e.key){
          case 'sections':number(row['grade'],1,6);number(row['cap'],1,6);break;
          case 'subjects':number(row['priority'],1,3);break;
          case 'teachers':number(row['weekly'],1,42);number(row['daily'],1,7);number(row['consecutive'],1,row['daily'] as int);break;
          case 'requirements':number(row['count'],1,35);if(row['repeat'] is! bool)fail('خيار تكرار غير صالح');break;
          case 'qualifications':number(row['grade'],1,6);break;
          case 'teacherBlocks':number(row['day'],1,7);number(row['slot'],1,7);break;
          case 'subjectBlocks':case 'nonTeaching':number(row['slot'],1,7);break;
        }
        for(final ref in {'section':'sections','subject':'subjects','teacher':'teachers'}.entries){
          if(row.containsKey(ref.key)&&!(ids[ref.value]?.contains(row[ref.key])??false))fail('ارتباط مفقود: '+ref.key);
        }
        final key=switch(e.key){
          'sections'=>'${row['grade']}:${row['name'].toString().trim()}',
          'subjects'||'teachers'=>row['name'].toString().trim(),
          'requirements'=>'${row['section']}:${row['subject']}',
          'qualifications'=>'${row['teacher']}:${row['subject']}:${row['grade']}',
          'subjectBlocks'=>'${row['subject']}:${row['slot']}',
          'teacherBlocks'=>'${row['teacher']}:${row['day']}:${row['slot']}',
          _=>row['slot'].toString()};
        if(!seen.add(key))fail('لا يجوز تكرار السجل: '+e.key);
      }
      ids[e.key]=rowIds;
    }
    if(['sections','subjects','teachers','requirements'].any((k)=>rows(m,k).isEmpty))fail('أضف صفاً ومادة ومعلماً ومتطلباً واحداً على الأقل');
    if(rows(m,'requirements').fold<int>(0,(n,r)=>n+(r['count'] as int))>420)fail('الحد الأقصى للسيناريو المحلي ٤٢٠ حصة');
    return m;
  }
  static Map<String,Object?> run(Map<String,Object?> input){
    final m=validate(input['scenario']),rules=ScheduleRules.read(input['rules']);
    final subjectNames={for(final s in rows(m,'subjects'))s['id']:s['name']};
    final sections=<Map<String,Object?>>[for(final s in rows(m,'sections'))rules.effectiveSection({'id':s['id'],'grade_id':s['grade'],'grade_name':grades[(s['grade'] as int)-1],'section_name':s['name'],'max_daily_lessons':s['cap'],'daily_limits_json':s['grade']==6&&s['cap']==6?'{"1":7}':'{}'})];
    final teachers=<Map<String,Object?>>[for(final t in rows(m,'teachers')){'id':t['id'],'name':t['name'],'weekly_load':t['weekly'],'max_daily_lessons':t['daily'],'max_consecutive_lessons':t['consecutive']}];
    final req=<Map<String,Object?>>[for(final r in rows(m,'requirements')){'section_id':r['section'],'subject_id':r['subject'],'subject_name':subjectNames[r['subject']],'weekly_lessons':r['count'],'max_daily_lessons':r['repeat']==true?2:1,'allow_same_day':r['repeat']==true?1:0}];
    final qualified=<String,Map<String,Object?>>{};
    final gradesAllowed=<Map<String,Object?>>[];
    for(final q in rows(m,'qualifications')){
      qualified['${q['teacher']}:${q['subject']}']={'teacher_id':q['teacher'],'subject_id':q['subject']};
      gradesAllowed.add({'teacher_id':q['teacher'],'subject_id':q['subject'],'grade_id':q['grade']});
    }
    final qualifications=qualified.values.toList();
    final blocked=<Map<String,Object?>>[for(final b in rows(m,'subjectBlocks')){'subject_id':b['subject'],'slot_id':b['slot']}];
    final unavailable=<Map<String,Object?>>[for(final b in rows(m,'teacherBlocks')){'teacher_id':b['teacher'],'day_id':b['day'],'slot_id':b['slot'],'is_available':0}];
    final disabled=rows(m,'nonTeaching').map((b)=>b['slot']).toSet();
    final days=<Map<String,Object?>>[for(var i=1;i<=7;i++)rules.effectiveDay({'id':i,'name':weekdays[i-1],'position':i-1,'is_active':(m['days'] as List).contains(i)?1:0})];
    final slots=<Map<String,Object?>>[for(var i=1;i<=7;i++){'id':i,'name':'الحصة $i','position':i-1,'kind':disabled.contains(i)?'break':'lesson','is_available':disabled.contains(i)?0:1}];
    final result=const AutoSchedulerService(nodeLimit:40000).generate(sections:sections,requirements:req,teachers:teachers,qualifications:qualifications,teacherSubjectGrades:gradesAllowed,days:days,slots:slots,subjectBlockedSlots:blocked,teacherAvailability:unavailable,subjectPreferences:[for(final s in rows(m,'subjects')){'id':s['id'],'morning_priority':s['priority']}],preference:input['preference'] as String? ?? 'minimal_changes',timeLimit:const Duration(seconds:5));
    final scanned=<Map<String,Object?>>[...result.placements];
    if(input['duplicateForAudit']==true&&scanned.isNotEmpty)scanned.add(Map<String,Object?>.of(scanned.first)..remove('id'));
    final issues=const ConflictDetectionService().scan(entries:scanned,requirements:req,sections:sections,days:days,slots:slots,teachers:teachers,qualifications:qualifications,teacherSubjectGrades:gradesAllowed,subjectBlockedSlots:blocked,teacherAvailability:unavailable);
    return {'requested':result.requestedCount,'placed':result.placements.length,'complete':result.complete,'placements':result.placements,'messages':[...result.unscheduled,...result.dailySpreadIssues,...issues.map((e)=>e.message)],'limited':result.searchLimitReached,'issues':[for(final i in issues){'type':i.type,'severity':i.severity,'message':i.message,'section':i.sectionId,'teacher':i.teacherId,'day':i.dayId,'slot':i.slotId,'subject':i.subjectId,'suggestion':i.suggestion}],'injected':scanned.length!=result.placements.length};
  }
  static List<Map<String,Object?>> compare(Map<String,Object?> input){
    final output=<Map<String,Object?>>[];
    for(final preference in ['minimal_changes','teacher_gaps','balanced_subjects']){
      final clock=Stopwatch()..start();
      final r=run({...input,'preference':preference});
      final cells=<String,List<int>>{};
      for(final p in (r['placements'] as List).cast<Map>()){
        (cells['${p['teacher_id']}:${p['day_id']}']??=[]).add(p['slot_id'] as int);
      }
      var gaps=0;
      for(final list in cells.values){list.sort();gaps+=list.last-list.first+1-list.toSet().length;}
      output.add({'preference':preference,'placed':r['placed'],'requested':r['requested'],'complete':r['complete'],'gaps':gaps,'issues':(r['issues'] as List).length,'limited':r['limited'],'elapsed':clock.elapsedMilliseconds});
    }
    return output;
  }
}

class ScheduleScenarioEditor extends StatefulWidget{
  const ScheduleScenarioEditor({super.key,required this.initial,required this.rules,required this.preference});
  final Map<String,dynamic> initial;
  final Object? rules;
  final String preference;
  @override State<ScheduleScenarioEditor> createState()=>_ScheduleScenarioEditorState();
}
class _ScheduleScenarioEditorState extends State<ScheduleScenarioEditor>{
  late Map<String,dynamic> draft=ScheduleScenario.copy(widget.initial);
  final labels={'sections':'الصفوف والشعب','subjects':'المواد والأولوية الصباحية','teachers':'المعلمون والأعباء','requirements':'متطلبات الحصص','qualifications':'تأهيل المعلم للمادة والصف','subjectBlocks':'الحصص الممنوعة للمواد','teacherBlocks':'أوقات عدم تفرغ المعلمين','nonTeaching':'فترات ليست للتدريس'};
  final icons={'sections':Icons.school_outlined,'subjects':Icons.menu_book_outlined,'teachers':Icons.people_outline,'requirements':Icons.numbers,'qualifications':Icons.verified_user_outlined,'subjectBlocks':Icons.block,'teacherBlocks':Icons.event_busy,'nonTeaching':Icons.free_breakfast_outlined};
  List<Map<String,dynamic>> rows(String k)=>ScheduleScenario.rows(draft,k);
  String name(String table,Object? id)=>rows(table).where((r)=>r['id']==id).map((r)=>table=='sections'?ScheduleScenario.grades[(r['grade'] as int)-1]+' '+r['name'].toString():r['name'].toString()).firstOrNull??'غير موجود';
  int newId(String k)=>rows(k).fold<int>(0,(n,r)=>(r['id'] as int)>n?r['id'] as int:n)+1;
  String? error;
  bool busy=false;
  List<Map<String,Object?>>? comparison;
  void changed(VoidCallback action){setState((){action();error=null;comparison=null;});}
  String rowLabel(String key,Map r)=>switch(key){
    'sections'=>name(key,r['id'])+' • ${r['cap']} حصص',
    'subjects'=>'${r['name']} • أولوية ${r['priority']}',
    'teachers'=>'${r['name']} • أسبوعياً ${r['weekly']} • يومياً ${r['daily']}',
    'requirements'=>name('sections',r['section'])+' • '+name('subjects',r['subject'])+' • ${r['count']} حصص',
    'qualifications'=>name('teachers',r['teacher'])+' • '+name('subjects',r['subject'])+' • '+ScheduleScenario.grades[(r['grade'] as int)-1],
    'subjectBlocks'=>name('subjects',r['subject'])+' • الحصة ${r['slot']}',
    'teacherBlocks'=>name('teachers',r['teacher'])+' • '+ScheduleScenario.weekdays[(r['day'] as int)-1]+' • الحصة ${r['slot']}',
    _=>'الحصة ${r['slot']}'};
  Future<void> edit(String key,[Map<String,dynamic>? old])async{
    if(busy)return;
    if(key=='requirements'&&(rows('sections').isEmpty||rows('subjects').isEmpty)||key=='qualifications'&&(rows('teachers').isEmpty||rows('subjects').isEmpty)||key=='subjectBlocks'&&rows('subjects').isEmpty||key=='teacherBlocks'&&rows('teachers').isEmpty){
      setState(()=>error='أضف الجداول الأساسية أولاً');return;
    }
    final r=old==null?<String,dynamic>{...switch(key){
      'sections'=>{'id':newId(key),'name':'أ','grade':1,'cap':6},
      'subjects'=>{'id':newId(key),'name':'','priority':1},
      'teachers'=>{'id':newId(key),'name':'','weekly':30,'daily':6,'consecutive':4},
      'requirements'=>{'section':rows('sections').first['id'],'subject':rows('subjects').first['id'],'count':5,'repeat':false},
      'qualifications'=>{'teacher':rows('teachers').first['id'],'subject':rows('subjects').first['id'],'grade':1},
      'subjectBlocks'=>{'subject':rows('subjects').first['id'],'slot':1},
      'teacherBlocks'=>{'teacher':rows('teachers').first['id'],'day':1,'slot':1},
      _=>{'slot':1}}}:Map<String,dynamic>.of(old);
    final result=await showDialog<Map<String,dynamic>>(context:context,builder:(c)=>StatefulBuilder(builder:(c,refresh){
      Widget pick(String k,String title,Map<int,String> values)=>DropdownButtonFormField<int>(key:ValueKey(k),initialValue:r[k] as int,decoration:InputDecoration(labelText:title),isExpanded:true,items:[for(final e in values.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v){if(v!=null)refresh(()=>r[k]=v);});
      Widget numField(String k,String title,int max)=>pick(k,title,{for(var i=1;i<=max;i++)i:'$i'});
      Widget ref(String k,String table,String title)=>pick(k,title,{for(final v in rows(table))v['id'] as int:name(table,v['id'])});
      Widget grade()=>pick('grade','الصف',{for(var i=1;i<=6;i++)i:ScheduleScenario.grades[i-1]});
      return AlertDialog(title:Text(labels[key]!),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        if(r.containsKey('name'))TextFormField(initialValue:r['name'] as String,maxLength:60,decoration:const InputDecoration(labelText:'الاسم'),onChanged:(v)=>r['name']=v.trim()),
        if(r.containsKey('section'))ref('section','sections','الشعبة'),
        if(r.containsKey('teacher'))ref('teacher','teachers','المعلم'),
        if(r.containsKey('subject'))ref('subject','subjects','المادة'),
        if(r.containsKey('grade'))grade(),
        if(r.containsKey('cap'))numField('cap','الحد اليومي',6),
        if(r.containsKey('weekly'))numField('weekly','النصاب الأسبوعي',42),
        if(r.containsKey('daily'))numField('daily','الحد اليومي للمعلم',7),
        if(r.containsKey('consecutive'))numField('consecutive','الحصص المتتالية',7),
        if(r.containsKey('priority'))pick('priority','أولوية الحصص المبكرة',{1:'عادية',2:'مرتفعة',3:'مرتفعة جداً'}),
        if(r.containsKey('count'))numField('count','عدد الحصص أسبوعياً',35),
        if(r.containsKey('repeat'))SwitchListTile(title:const Text('السماح بتكرار المادة عند الحاجة'),value:r['repeat']==true,onChanged:(v)=>refresh(()=>r['repeat']=v)),
        if(r.containsKey('day'))pick('day','اليوم',{for(var i=1;i<=7;i++)i:ScheduleScenario.weekdays[i-1]}),
        if(r.containsKey('slot'))numField('slot','الحصة',7),
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(c),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,r),child:const Text('تطبيق'))]);
    }));
    if(result==null||!mounted)return;
    changed((){if(old==null){rows(key).add(result);}else{rows(key)[rows(key).indexOf(old)]=result;}});
  }
  Future<void> remove(String key,Map<String,dynamic> r)async{
    final refKey={'sections':'section','subjects':'subject','teachers':'teacher'}[key];
    final linked=refKey==null?false:labels.keys.any((table)=>rows(table).any((v)=>v[refKey]==r['id']));
    if(linked){setState(()=>error='احذف ارتباطات السجل أولاً حتى لا تضيع المتطلبات أو التأهيلات');return;}
    final ok=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('حذف السجل من السيناريو؟'),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('حذف'))]));
    if(ok==true&&mounted)changed(()=>rows(key).remove(r));
  }
  Future<void> compare()async{
    if(busy)return;
    try{
      final validated=ScheduleScenario.validate(draft);
      setState((){busy=true;error=null;comparison=null;});
      final results=await compute(ScheduleScenario.compare,<String,Object?>{'scenario':validated,'rules':widget.rules,'preference':widget.preference});
      if(mounted)setState(()=>comparison=results);
    }catch(e){if(mounted)setState(()=>error=e.toString());}finally{if(mounted)setState(()=>busy=false);}
  }
  void save(){try{Navigator.pop(context,ScheduleScenario.validate(draft));}catch(e){setState(()=>error=e.toString());}}
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('محرر سيناريو المدرسة')),body:ListView(padding:const EdgeInsets.all(12),children:[
    const Text('بيانات اختبار محلية فقط. اربط كل معلم بالمادة والصف صراحةً. لا تمنح المؤهلات الناقصة إذناً تلقائياً.'),
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      const Text('أيام الدوام'),Wrap(spacing:6,children:[for(var i=1;i<=7;i++)FilterChip(label:Text(ScheduleScenario.weekdays[i-1]),selected:(draft['days'] as List).contains(i),onSelected:busy?null:(v)=>changed((){final days=draft['days'] as List;if(v){days.add(i);}else{days.remove(i);}}))])
    ]))),
    for(final key in labels.keys)Card(child:ExpansionTile(key:PageStorageKey(key),leading:Icon(icons[key]),title:Text(labels[key]!),subtitle:Text('${rows(key).length} سجل'),children:[
      for(final r in rows(key))ListTile(title:Text(rowLabel(key,r)),onTap:busy?null:()=>edit(key,r),trailing:IconButton(onPressed:busy?null:()=>remove(key,r),icon:const Icon(Icons.delete_outline))),
      OutlinedButton.icon(onPressed:busy?null:()=>edit(key),icon:const Icon(Icons.add),label:const Text('إضافة سجل')),
    ])),
    if(error!=null)Text(error!,style:TextStyle(color:Theme.of(context).colorScheme.error)),
    FilledButton.tonalIcon(onPressed:busy?null:compare,icon:const Icon(Icons.analytics_outlined),label:const Text('قارن استراتيجيات المحرك الثلاث')),
    if(busy)const LinearProgressIndicator(),
    if(comparison!=null)for(final r in comparison!)Card(child:ListTile(title:Text(const {'minimal_changes':'أقل تغييرات','teacher_gaps':'تقليل فراغ المعلمين','balanced_subjects':'توازن المواد'}[r['preference']]??''),subtitle:Text('الموزع ${r['placed']} / ${r['requested']} • فراغات ${r['gaps']} • ملاحظات ${r['issues']} • ${r['elapsed']} ms${r['limited']==true?' • بلغ حد البحث':''}'))),
    FilledButton.icon(onPressed:busy?null:save,icon:const Icon(Icons.save),label:const Text('اعتماد السيناريو المخصص')),
  ]));
}
""",encoding='utf-8')
canvas_patch('lib/local_functional.dart',"import 'native_preview/bell/domain.dart' as bell;","import 'native_preview/bell/domain.dart' as bell;\nimport 'native_preview/schedule_scenario.dart';")
canvas_patch('lib/local_functional.dart',"keys(scheduleDefaults.keys);","keys([...scheduleDefaults.keys,'scenario']);\n        if(map.containsKey('scenario'))map['scenario']=ScheduleScenario.validate(map['scenario']);")
canvas_patch('lib/native_preview/schedule_lab.dart',"import '../schedule_rules.dart';","import '../schedule_rules.dart';\nimport 'schedule_scenario.dart';")
canvas_patch('lib/native_preview/schedule_lab.dart',"  final rules=ScheduleRules.read(input['rules']);","  if(input['scenario']!=null)return ScheduleScenario.run(input);\n  final rules=ScheduleRules.read(input['rules']);")
canvas_patch('lib/native_preview/schedule_lab.dart',"  bool busy=false;","  bool busy=false;\n  late Map<String,dynamic>? scenario=profile['scenario'] as Map<String,dynamic>?;\n  Future<void> editScenario()async{\n    final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>ScheduleScenarioEditor(initial:scenario??ScheduleScenario.sample(),rules:widget.settings['scheduleRules'],preference:preference)));\n    if(next!=null&&mounted)change(()=>scenario=next);\n  }")
canvas_patch('lib/native_preview/schedule_lab.dart',"'repeat':repeat,'preference':preference};","'repeat':repeat,'preference':preference,if(scenario!=null)'scenario':scenario};")
canvas_patch('lib/native_preview/schedule_lab.dart',"    final rules=ScheduleRules.read(widget.settings['scheduleRules']);","""    final rules=ScheduleRules.read(widget.settings['scheduleRules']);
    final custom=scenario;
    final sectionRows=custom==null?<Map<String,dynamic>>[for(var i=1;i<=(twoSections?2:1);i++){'id':i,'name':i==1?'أ':'ب'}]:ScheduleScenario.rows(custom,'sections');
    final names=custom==null?<Object?,Object?>{...demoSubjects}:{for(final r in ScheduleScenario.rows(custom,'subjects'))r['id']:r['name']};
    final teacherRows=custom==null?<Map<String,dynamic>>[{'id':5,'name':'معلم الرياضيات'},{'id':6,'name':'معلم العربية'}]:ScheduleScenario.rows(custom,'teachers');""")
canvas_patch('lib/native_preview/schedule_lab.dart',"      const SizedBox(height:10),const Text('أيام المدرسة التجريبية'),","""      FilledButton.tonalIcon(onPressed:busy?null:editScenario,icon:const Icon(Icons.tune),label:Text(custom==null?'تخصيص مدرسة متعددة الصفوف والمعلمين':'تحرير السيناريو المخصص')),
      if(custom!=null)...[Text('السيناريو المخصص: ${sectionRows.length} شعبة • ${teacherRows.length} معلم • ${names.length} مادة'),TextButton(onPressed:busy?null:()=>change(()=>scenario=null),child:const Text('استخدام النموذج المبسط بدلاً منه'))],
      if(custom==null)...[
      const SizedBox(height:10),const Text('أيام المدرسة التجريبية'),""")
canvas_patch('lib/native_preview/schedule_lab.dart',"      NativeElement(id:'native/schedule/preference',","      ],NativeElement(id:'native/schedule/preference',")
canvas_patch('lib/native_preview/schedule_lab.dart',"        for(var section=1;section<=(twoSections?2:1);section++)...[","        for(final section in sectionRows)...[")
canvas_patch('lib/native_preview/schedule_lab.dart',"Text('شعبة ${section==1?\"أ\":\"ب\"}',style:Theme.of(context).textTheme.titleMedium),","Text('شعبة ${section['name']}${section['grade']!=null?' • '+ScheduleScenario.grades[(section['grade'] as int)-1]:''}',style:Theme.of(context).textTheme.titleMedium),")
canvas_patch('lib/native_preview/schedule_lab.dart',"p['section_id']==section&&p['day_id']==day&&p['slot_id']==slot","p['section_id']==section['id']&&p['day_id']==day&&p['slot_id']==slot")
canvas_patch('lib/native_preview/schedule_lab.dart',"demoSubjects[p['subject_id']]??''","names[p['subject_id']]?.toString()??''")
canvas_patch('lib/native_preview/schedule_lab.dart',"        ],for(final msg in messages)","""        ],
        const Divider(),const Text('جداول المعلمين الأسبوعية'),
        for(final teacher in teacherRows)...[
          Text(teacher['name'].toString(),style:Theme.of(context).textTheme.titleMedium),
          SingleChildScrollView(scrollDirection:Axis.horizontal,child:DataTable(columns:[const DataColumn(label:Text('اليوم')),for(var slot=1;slot<=7;slot++)DataColumn(label:Text('$slot'))],rows:[for(var day=1;day<=7;day++)DataRow(cells:[DataCell(Text(demoDays[day-1])),for(var slot=1;slot<=7;slot++)DataCell(Text(placements.where((p)=>p['teacher_id']==teacher['id']&&p['day_id']==day&&p['slot_id']==slot).map((p)=>'${names[p['subject_id']]??''} / ${sectionRows.firstWhere((s)=>s['id']==p['section_id'])['name']}').join(' / ')))])])),
        ],
        const Divider(),const Text('المتطلبات والتعارضات'),
        if(custom!=null)for(final req in ScheduleScenario.rows(custom,'requirements'))ListTile(title:Text('${sectionRows.firstWhere((s)=>s['id']==req['section'])['name']} • ${names[req['subject']]}'),subtitle:Text('مطلوب ${req['count']} • موزع ${placements.where((p)=>p['section_id']==req['section']&&p['subject_id']==req['subject']).length} • متبقٍ ${(req['count'] as int)-placements.where((p)=>p['section_id']==req['section']&&p['subject_id']==req['subject']).length}')),
        for(final msg in messages)""")
(root/'test/schedule_scenario_test.dart').write_text("""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import '../lib/native_preview/schedule_scenario.dart';
import '../lib/native_preview/schedule_lab.dart';
import '../lib/local_functional.dart';

void main(){
 test('scenario is local, validates links and preserves explicit grade authorizations',(){
   final m=ScheduleScenario.sample();
   ScheduleScenario.rows(m,'sections').add({'id':2,'grade':3,'name':'ب','cap':6});
   ScheduleScenario.rows(m,'requirements').add({'section':2,'subject':1,'count':3,'repeat':false});
   final profile=LocalFunctional.read('schedule',{'scenario':m});
   final restored=LocalFunctional.read('schedule',jsonDecode(jsonEncode(profile)));
   expect(restored['scenario'],m);
   final r=runScheduleLab(scheduleLabInput({LocalFunctional.key:restored}));
   expect(r['requested'],13);
   expect((r['placements'] as List).cast<Map>().every((p)=>p['section_id']!=2),true);
   expect(r['complete'],false);
   ScheduleScenario.rows(m,'qualifications').add({'teacher':1,'subject':1,'grade':3});
   final next=ScheduleScenario.run({'scenario':m,'preference':'balanced_subjects'});
   expect((next['placements'] as List).cast<Map>().where((p)=>p['section_id']==2).length,3);
   ScheduleScenario.rows(m,'requirements').first['subject']=999;
   expect(()=>ScheduleScenario.validate(m),throwsFormatException);
 });
 test('subject restrictions, teacher availability and non-teaching periods are enforced',(){
   final m=ScheduleScenario.sample();
   ScheduleScenario.rows(m,'subjectBlocks').add({'subject':1,'slot':1});
   ScheduleScenario.rows(m,'teacherBlocks').add({'teacher':1,'day':1,'slot':2});
   ScheduleScenario.rows(m,'nonTeaching').add({'slot':3});
   final r=ScheduleScenario.run({'scenario':m,'preference':'minimal_changes'});
   final p=(r['placements'] as List).cast<Map>();
   expect(p,isNotEmpty);
   expect(p.every((x)=>x['slot_id']!=3),true);
   expect(p.where((x)=>x['subject_id']==1).every((x)=>x['slot_id']!=1),true);
   expect(p.where((x)=>x['teacher_id']==1&&x['day_id']==1).every((x)=>x['slot_id']!=2),true);
   final compared=ScheduleScenario.compare({'scenario':m,'preference':'minimal_changes'});
   expect(compared.length,3);
   expect(compared.every((x)=>x['requested']==10),true);
 });
}
""",encoding='utf-8')
print('Studio: bounded editable multi-grade scheduling scenario, explicit qualifications, restrictions, teacher tables and strategy comparisons integrated.')


# Bell policy editor is backed by the original PlannerState/Seasonal/DayOverride
# models. No Android notification scheduling or access to school records.
(root/'lib/native_preview/bell_policy.dart').write_text("""import 'package:flutter/material.dart';
import 'bell/domain.dart' as bell;

class BellLocalPolicy {
  static Never bad(String reason)=>throw FormatException(reason);
  static int integer(Object? v,int min,int max){if(v is! int||v<min||v>max)bad('قيمة تنبيه غير صالحة');return v;}
  static String string(Object? v,int max){if(v is! String||v.length>max)bad('نص غير صالح');return v;}
  static bool boolean(Object? v){if(v is! bool)bad('خيار تنبيه غير صالح');return v;}
  static String date(Object? v,{bool allowEmpty=false}){
    if(v==''&&allowEmpty)return '';
    final s=string(v,10);
    if(!RegExp(r'^\\d{4}-\\d{2}-\\d{2}$').hasMatch(s)||DateTime.tryParse(s)==null||bell.dateKey(DateTime.parse(s))!=s)bad('تاريخ غير صالح');
    return s;
  }
  static Map<String,dynamic> lessonJson(bell.Lesson l)=>{'subject':l.subject,'grade':l.grade,'start':l.start,'end':l.end,'enabled':l.enabled,'mode':l.mode,
    'section':l.section,'place':l.place,'vibrationCount':l.vibrationCount,'allowSpeech':l.allowSpeech};
  static bell.Lesson lesson(Object? raw,String id){
    if(raw is! Map)bad('حصة غير صالحة');
    const requiredKeys={'subject','grade','start','end','enabled','mode'};
    if(!raw.keys.toSet().containsAll(requiredKeys)||raw.keys.any((k)=>!{...requiredKeys,'section','place','vibrationCount','allowSpeech'}.contains(k)))bad('حقول حصة غير صالحة');
    if(!['',...bell.subjects].contains(raw['subject'])||!['',...bell.grades].contains(raw['grade'])||!bell.alertNames.containsKey(raw['mode']))bad('المادة أو الصف أو التنبيه غير صالح');
    final start=integer(raw['start'],0,1438),end=integer(raw['end'],1,1439);
    if(start>=end)bad('نهاية الحصة يجب أن تتبع بدايتها');
    return bell.Lesson(id:id,subject:raw['subject'] as String,grade:raw['grade'] as String,start:start,end:end,enabled:boolean(raw['enabled']),mode:raw['mode'] as String,
      section:string(raw['section']??'',40),place:string(raw['place']??'',80),vibrationCount:integer(raw['vibrationCount']??0,0,12),allowSpeech:boolean(raw['allowSpeech']??true));
  }
  static void apply(bell.PlannerState s,Map m){
    final raw=m['seasonal'];
    if(raw!=null){
      if(raw is! Map||raw.length!=6||!const {'type','from','until','start','duration','rest'}.containsAll(raw.keys)||!['normal','custom'].contains(raw['type']))bad('نمط الدوام الموسمي غير صالح');
      final active=raw['type']!='normal',from=date(raw['from'],allowEmpty:!active),until=date(raw['until'],allowEmpty:!active);
      final start=integer(raw['start'],0,1438),duration=integer(raw['duration'],10,120),rest=integer(raw['rest'],0,60);
      if(active&&(from.compareTo(until)>0||start+6*duration+5*rest>=1440))bad('راجع تاريخ الدوام ونهاية الحصة السادسة');
      s.seasonal=bell.Seasonal(type:raw['type'] as String,from:from,until:until,start:start,duration:duration,rest:rest);
    }
    final exceptions=m['exceptions'];
    if(exceptions!=null){
      if(exceptions is! Map||exceptions.length>60)bad('تجاوز حد الاستثناءات المحلية');
      for(final e in exceptions.entries){
        final key=date(e.key),v=e.value;
        if(v is! Map||v.length!=2||!v.containsKey('closed')||!v.containsKey('lessons')||v['lessons'] is! List||(v['lessons'] as List).length>6)bad('استثناء يوم غير صالح');
        final closed=boolean(v['closed']);
        if(closed&&(v['lessons'] as List).isNotEmpty)bad('اليوم المغلق لا يحتوي حصصاً');
        final rows=<bell.Lesson>[for(var i=0;i<(v['lessons'] as List).length;i++)lesson(v['lessons'][i],'exception_${key}_$i')];
        final effective=rows.where((l)=>l.enabled).toList()..sort((a,b)=>a.start.compareTo(b.start));
        for(var i=0;i<effective.length;i++){
          if(!effective[i].configured)bad('استثناء ناقص المادة أو الصف');
          if(i>0&&effective[i].start<effective[i-1].end)bad('تداخل في حصص الاستثناء');
        }
        s.exceptions[key]=bell.DayOverride(closed:closed,lessons:rows);
      }
    }
    if(m.containsKey('vacationUntil'))s.vacationUntil=date(m['vacationUntil'],allowEmpty:true);
    final alerts=m['alerts'];
    if(alerts!=null){
      if(alerts is! Map||alerts.keys.any((k)=>!const {'enabled','speech','endAlert','reminder','vibration','speechText'}.contains(k))||alerts.length!=6)bad('خيارات التنبيه غير صالحة');
      s.enabled=boolean(alerts['enabled']);s.speech=boolean(alerts['speech']);s.endAlert=boolean(alerts['endAlert']);
      s.reminder=integer(alerts['reminder'],0,60);s.speechText=string(alerts['speechText'],240);
      final v=alerts['vibration'];
      if(v is! Map||v.length!=3||!const {'count','pulse','gap'}.containsAll(v.keys))bad('نمط الاهتزاز غير صالح');
      s.vibration=bell.VibrationProfile(count:integer(v['count'],1,12),pulse:integer(v['pulse'],80,700),gap:integer(v['gap'],70,650));
    }
  }
  static Map<String,dynamic> extras(bell.PlannerState s)=>{'seasonal':s.seasonal.toJson(),
    'exceptions':{for(final e in s.exceptions.entries)e.key:{'closed':e.value.closed,'lessons':[for(final l in e.value.lessons)lessonJson(l)]}},
    'vacationUntil':s.vacationUntil,
    'alerts':{'enabled':s.enabled,'speech':s.speech,'endAlert':s.endAlert,'reminder':s.reminder,'speechText':s.speechText,'vibration':s.vibration.toJson()}};
}

class BellRulesEditor extends StatefulWidget{
  const BellRulesEditor({super.key,required this.initial});
  final bell.PlannerState initial;
  @override State<BellRulesEditor> createState()=>_BellRulesEditorState();
}
class _BellRulesEditorState extends State<BellRulesEditor>{
  late bell.PlannerState draft=widget.initial.clone();
  DateTime selected=bell.dayDate(DateTime.now());
  int delay=15;
  String? error;
  void apply(VoidCallback f)=>setState((){try{f();error=null;}catch(e){error=e.toString();}});
  Future<DateTime?> pickDate(String current)async{
    final now=DateTime.now(),initial=DateTime.tryParse(current)??now;
    final first=DateTime(2000),last=DateTime(2100,12,31);
    return showDatePicker(context:context,firstDate:first,lastDate:last,initialDate:initial.isBefore(first)||initial.isAfter(last)?now:initial);
  }
  void season({String? type,String? from,String? until,int? start,int? duration,int? rest}){
    final s=draft.seasonal;
    draft.seasonal=bell.Seasonal(type:type??s.type,from:from??s.from,until:until??s.until,start:start??s.start,duration:duration??s.duration,rest:rest??s.rest);
  }
  Future<void> seasonDate(bool first)async{
    final chosen=await pickDate(first?draft.seasonal.from:draft.seasonal.until);
    if(chosen!=null&&mounted)apply(()=>season(from:first?bell.dateKey(chosen):null,until:first?null:bell.dateKey(chosen)));
  }
  void save(){
    try{
      final checked=draft.clone();
      checked.exceptions.clear();
      BellLocalPolicy.apply(checked,BellLocalPolicy.extras(draft));
      if(bell.audit(checked).isNotEmpty)throw const FormatException('راجع أوقات الحصص الأسبوعية أولاً');
      Navigator.pop(context,checked);
    }catch(e){setState(()=>error=e.toString());}
  }
  Widget slider(String label,int value,int min,int max,ValueChanged<int> f)=>ListTile(title:Text(label),subtitle:Slider(value:value.toDouble(),min:min.toDouble(),max:max.toDouble(),divisions:max-min,onChanged:(v)=>apply(()=>f(v.round()))),trailing:Text('$value'));
  Widget block(String title,IconData icon,List<Widget> items)=>Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[ListTile(leading:Icon(icon),title:Text(title,style:Theme.of(context).textTheme.titleMedium)),...items])));
  @override Widget build(BuildContext context){
    final s=draft.seasonal,key=bell.dateKey(selected);
    final effective=draft.vacation(selected)?<bell.Lesson>[]:draft.effective(selected);
    final next=draft.next(selected);
    return Scaffold(appBar:AppBar(title:const Text('قواعد الجرس المتقدمة')),body:ListView(padding:const EdgeInsets.all(12),children:[
      const Text('المحرر يغيّر محرك المعاينة المحلي الحقيقي. لا يشغّل صوتاً أو يهتز أو يرسل إشعار Android من تطبيق الإدارة.'),
      block('١. الدوام الموسمي',Icons.calendar_month,[
        SwitchListTile(title:const Text('دوام خاص خلال فترة محددة'),value:s.type!='normal',onChanged:(v)=>apply(()=>season(type:v?'custom':'normal',from:v&&s.from.isEmpty?key:null,until:v&&s.until.isEmpty?key:null))),
        if(s.type!='normal')...[
          ListTile(title:const Text('من تاريخ'),subtitle:Text(s.from),onTap:()=>seasonDate(true)),
          ListTile(title:const Text('إلى تاريخ'),subtitle:Text(s.until),onTap:()=>seasonDate(false)),
          ListTile(title:const Text('بداية الحصة الأولى'),subtitle:Text(bell.clock(s.start)),onTap:()async{final t=await showTimePicker(context:context,initialTime:TimeOfDay(hour:s.start~/60,minute:s.start%60));if(t!=null&&mounted)apply(()=>season(start:t.hour*60+t.minute));}),
          slider('مدة الحصة بالدقائق',s.duration,10,120,(v)=>season(duration:v)),
          slider('مدة الاستراحة بالدقائق',s.rest,0,60,(v)=>season(rest:v)),
        ],
      ]),
      block('٢. العطلات والاستثناءات',Icons.event_busy,[
        ListTile(title:const Text('تاريخ الاختبار أو الاستثناء'),subtitle:Text(key),onTap:()async{final d=await pickDate(key);if(d!=null&&mounted)apply(()=>selected=d);}),
        ListTile(title:const Text('عطلة ممتدة حتى'),subtitle:Text(draft.vacationUntil.isEmpty?'غير مفعلة':draft.vacationUntil),onTap:()async{final d=await pickDate(draft.vacationUntil);if(d!=null&&mounted)apply(()=>draft.vacationUntil=bell.dateKey(d));}),
        if(draft.vacationUntil.isNotEmpty)TextButton(onPressed:()=>apply(()=>draft.vacationUntil=''),child:const Text('إلغاء العطلة الممتدة')),
        Wrap(spacing:8,children:[
          OutlinedButton.icon(onPressed:()=>apply(()=>draft.exceptions[key]=bell.DayOverride(closed:true)),icon:const Icon(Icons.event_busy),label:const Text('تعطيل هذا اليوم')),
          OutlinedButton.icon(onPressed:()=>apply(()=>draft.exceptions.remove(key)),icon:const Icon(Icons.restore),label:const Text('استعادة الدوام العادي')),
        ]),
        slider('تأخير الحصص بالدقائق',delay,1,180,(v)=>delay=v),
        FilledButton.tonalIcon(onPressed:effective.isEmpty?null:()=>apply(()=>draft=bell.delayDay(draft,selected,0,delay)),icon:const Icon(Icons.update),label:const Text('تأخير دوام هذا التاريخ')),
        for(final e in draft.exceptions.entries)ListTile(title:Text(e.key),subtitle:Text(e.value.closed?'تعطيل اليوم':'جدول استثنائي • ${e.value.lessons.length} حصص'),onTap:()=>apply(()=>selected=DateTime.parse(e.key)),trailing:IconButton(onPressed:()=>apply(()=>draft.exceptions.remove(e.key)),icon:const Icon(Icons.delete_outline))),
      ]),
      block('٣. سياسة التنبيه',Icons.notifications_active_outlined,[
        SwitchListTile(title:const Text('تفعيل التنبيه في السياسة التجريبية'),value:draft.enabled,onChanged:(v)=>apply(()=>draft.enabled=v)),
        SwitchListTile(title:const Text('تنبيه انتهاء الحصة'),value:draft.endAlert,onChanged:(v)=>apply(()=>draft.endAlert=v)),
        SwitchListTile(title:const Text('إعلان المادة والصف'),value:draft.speech,onChanged:(v)=>apply(()=>draft.speech=v)),
        slider('التذكير قبل الحصة بالدقائق',draft.reminder,0,60,(v)=>draft.reminder=v),
        slider('عدد الاهتزازات',draft.vibration.count,1,12,(v)=>draft.vibration=draft.vibration.copyWith(count:v)),
        slider('طول الاهتزاز (مللي ثانية)',draft.vibration.pulse,80,700,(v)=>draft.vibration=draft.vibration.copyWith(pulse:v)),
        slider('الفاصل بين الاهتزازات',draft.vibration.gap,70,650,(v)=>draft.vibration=draft.vibration.copyWith(gap:v)),
        TextFormField(initialValue:draft.speechText,maxLength:240,decoration:const InputDecoration(labelText:'صيغة الإعلان',helperText:'المتغيرات: {lesson} {subject} {grade}'),onChanged:(v)=>apply(()=>draft.speechText=v)),
      ]),
      block('٤. اختبار أثر السياسة',Icons.fact_check_outlined,[
        Text(key+' • ${effective.length} حصة فعالة'),
        for(var i=0;i<effective.length;i++)ListTile(title:Text(effective[i].subject+' • '+effective[i].grade),subtitle:Text(bell.clock(effective[i].start)+' – '+bell.clock(effective[i].end)+' • '+(bell.alertNames[effective[i].mode]??'')+'\\n'+(draft.speech&&effective[i].allowSpeech?draft.announcement(effective[i],i):'')+'\\n'+(effective[i].vibrates?'اهتزاز ${draft.vibrationFor(effective[i]).count} مرات':'')+(draft.reminder>0?' • تذكير قبل ${draft.reminder} دقيقة':'')+(draft.endAlert?' • تنبيه نهاية الحصة':'')),trailing:IconButton(tooltip:'تعليق الحصة لهذا التاريخ',onPressed:()=>apply(()=>draft=bell.pauseLessonForDate(draft,selected,effective[i].id)),icon:const Icon(Icons.pause_circle_outline))),
        Text(!draft.enabled?'التنبيه غير مفعّل في السياسة':next==null?'لا توجد حصة قادمة':'الحصة القادمة: '+bell.dateKey(next.at)+' '+bell.clock(next.lesson.start)),
      ]),
      if(error!=null)Text(error!,style:TextStyle(color:Theme.of(context).colorScheme.error)),
      FilledButton.icon(onPressed:save,icon:const Icon(Icons.save),label:const Text('اعتماد سياسة الجرس')),
    ]));
  }
}
""",encoding='utf-8')
canvas_patch('lib/local_functional.dart',"import 'native_preview/bell/domain.dart' as bell;","import 'native_preview/bell/domain.dart' as bell;\nimport 'native_preview/bell_policy.dart';")
canvas_patch('lib/local_functional.dart',"keys(['week','work']);","keys(['week','work','seasonal','exceptions','vacationUntil','alerts']);")
start_file=root/'lib/local_functional.dart'
src=start_file.read_text(encoding='utf-8')
start=src.index("          for(final row in day as List){")
end=src.index("        final state=bellState(map);",start)
src=src[:start]+"""          for(final row in day as List){BellLocalPolicy.lesson(row,'validation');}
        }
"""+src[end:]
start_file.write_text(src,encoding='utf-8')
canvas_patch('lib/local_functional.dart',"      final m=(week[d] as List)[i] as Map;\n      state.week[d][i]=state.week[d][i].copyWith(subject:m['subject'] as String,grade:m['grade'] as String,start:m['start'] as int,end:m['end'] as int,enabled:m['enabled'] as bool,mode:m['mode'] as String);\n    }}return state;","      final m=(week[d] as List)[i];\n      state.week[d][i]=BellLocalPolicy.lesson(m,'d${d}l${i+1}');\n    }}BellLocalPolicy.apply(state,map);return state;")
canvas_patch('lib/local_functional.dart',"static Map<String,dynamic> bellSnapshot(bell.PlannerState state)=>{'work':List<bool>.of(state.work),'week':[for(final day in state.week)[for(final l in day){'subject':l.subject,'grade':l.grade,'start':l.start,'end':l.end,'enabled':l.enabled,'mode':l.mode}]]};","static Map<String,dynamic> bellSnapshot(bell.PlannerState state)=>{'work':List<bool>.of(state.work),'week':[for(final day in state.week)[for(final l in day)BellLocalPolicy.lessonJson(l)]],...BellLocalPolicy.extras(state)};")
canvas_patch('lib/native_preview/bell_lab.dart',"import 'bell/domain.dart' as bell;","import 'bell/domain.dart' as bell;\nimport 'bell_policy.dart';")
canvas_patch('lib/native_preview/bell_lab.dart',"  late final data=LocalFunctional.bellState","  late var data=LocalFunctional.bellState")
canvas_patch('lib/native_preview/bell_lab.dart',"  int day=0;","""  int day=0;
  Future<void> policy()async{
    final next=await Navigator.of(context).push<bell.PlannerState>(MaterialPageRoute(builder:(_)=>BellRulesEditor(initial:data)));
    if(next!=null&&mounted)setState(()=>data=next);
  }
""")
bell_file=root/'lib/native_preview/bell_lab.dart'
bell_source=bell_file.read_text(encoding='utf-8')
bell_line=next(line for line in bell_source.splitlines() if "SwitchListTile(title:const Text('تفعيل الحصة التجريبية')" in line)
canvas_patch('lib/native_preview/bell_lab.dart',bell_line,"      TextFormField(initialValue:lesson.section,maxLength:40,decoration:const InputDecoration(labelText:'الشعبة'),onChanged:(v)=>lesson=lesson.copyWith(section:v)),\n      TextFormField(initialValue:lesson.place,maxLength:80,decoration:const InputDecoration(labelText:'مكان الدرس'),onChanged:(v)=>lesson=lesson.copyWith(place:v)),\n      SwitchListTile(title:const Text('السماح بالإعلان الصوتي لهذه الحصة'),value:lesson.allowSpeech,onChanged:(v)=>refresh(()=>lesson=lesson.copyWith(allowSpeech:v))),\n      DropdownButtonFormField<int>(initialValue:lesson.vibrationCount,decoration:const InputDecoration(labelText:'اهتزاز مخصص للحصة'),items:[const DropdownMenuItem(value:0,child:Text('حسب الإعداد العام')),for(var i=1;i<=12;i++)DropdownMenuItem(value:i,child:Text('$i'))],onChanged:(v){if(v!=null)refresh(()=>lesson=lesson.copyWith(vibrationCount:v));}),\n"+bell_line)
canvas_patch('lib/native_preview/bell_lab.dart',"    const Text('بطاقة الحصة ومحرك تدقيق الأوقات الأصليان • لا تُجدول تنبيهات حقيقية'),","    const Text('بطاقة الحصة ومحرك تدقيق الأوقات الأصليان • لا تُجدول تنبيهات حقيقية'),\n    if(widget.onSave!=null)FilledButton.tonalIcon(onPressed:policy,icon:const Icon(Icons.calendar_month),label:const Text('الدوام الموسمي والاستثناءات وسياسة التنبيه')),")
(root/'test/bell_policy_test.dart').write_text("""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import '../lib/local_functional.dart';
import '../lib/native_preview/bell/domain.dart' as bell;

void main(){
 test('seasonal schedule, day exceptions, per-lesson notification options survive local backup round trip',(){
   final s=LocalFunctional.bellState({});
   s.seasonal=const bell.Seasonal(type:'custom',from:'2026-12-06',until:'2026-12-10',start:510,duration:35,rest:5);
   s.week[0][0]=s.week[0][0].copyWith(section:'أ',place:'قاعة ١',vibrationCount:5,allowSpeech:false);
   s.exceptions['2026-12-07']=bell.DayOverride(closed:true);
   s.reminder=10;s.enabled=true;s.endAlert=true;s.speech=true;
   final restored=LocalFunctional.bellState(LocalFunctional.read('notifications',jsonDecode(jsonEncode(LocalFunctional.bellSnapshot(s)))));
   final sunday=DateTime(2026,12,6);
   expect(restored.effective(sunday).first.start,510);
   expect(restored.effective(sunday).first.section,'أ');
   expect(restored.vibrationFor(restored.effective(sunday).first).count,5);
   expect(restored.effective(sunday).first.allowSpeech,false);
   expect(restored.effective(sunday.add(const Duration(days:1))),isEmpty);
   expect(restored.reminder,10);expect(restored.endAlert,true);
   final delayed=bell.delayDay(restored,sunday,0,15);
   final saved=LocalFunctional.bellState(LocalFunctional.read('notifications',LocalFunctional.bellSnapshot(delayed)));
   expect(saved.effective(sunday).first.start,525);
   expect(saved.effective(sunday).first.section,'أ');
 });
 test('invalid dates and overlapping exceptional sessions are rejected',(){
   final s=LocalFunctional.bellState({});
   final m=LocalFunctional.bellSnapshot(s);
   m['vacationUntil']='2026-02-31';
   expect(()=>LocalFunctional.read('notifications',m),throwsFormatException);
   m['vacationUntil']='';
   final l=s.week[0].first;
   s.exceptions['2026-12-06']=bell.DayOverride(lessons:[l,l.copyWith(id:'duplicate')]);
   expect(()=>LocalFunctional.read('notifications',LocalFunctional.bellSnapshot(s)),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: bell seasonal schedules, dated exceptions, delay/pause, lesson vibration and announcement policy integrated with original engine.')


# Edit the genuine Qawaemi header geometry. Body column IDs, student-name
# mapping, source template identity and existing data remain unchanged.
(root/'lib/native_preview/qawaemi/header_policy.dart').write_text("""import 'dart:convert';
import 'model.dart';

class QawaemiHeaders{
  static Map<String,dynamic> copy(Map m)=>Map<String,dynamic>.from(jsonDecode(jsonEncode(m)) as Map);
  static Never fail(String message)=>throw FormatException(message);
  static Map<String,dynamic> original(Template t)=>copy({'cols':t.cols,'h':t.h,'weights':t.weights,
    'cells':[for(final c in t.cells){'label':c.label,'dir':c.dir,'x':c.x,'y':c.y,'span':c.span,'rs':c.rs}]});
  static List<Map<String,dynamic>> cells(Map m)=>(m['cells'] as List).cast<Map<String,dynamic>>();
  static Map<String,dynamic> check(Map raw){
    final m=copy(raw);
    if(m.length!=4||!const {'cols','h','weights','cells'}.containsAll(m.keys))fail('تعريف رأس جدول غير صالح');
    final cols=m['cols'],h=m['h'],weights=m['weights'],cs=m['cells'];
    if(cols is! int||cols<1||cols>32||h is! int||h<1||h>8||weights is! List||weights.length!=cols||weights.any((v)=>v is! num||!v.isFinite||v<0.4||v>8)||cs is! List||cs.isEmpty||cs.length>cols*h)fail('أبعاد رأس الجدول غير صالحة');
    final occupied=<int>{};
    for(final c in cells(m)){
      if(c.length!=6||!const {'label','dir','x','y','span','rs'}.containsAll(c.keys)||c['label'] is! String||(c['label'] as String).length>240||!['','btLr','tbRl'].contains(c['dir']))fail('خلية رأس غير صالحة');
      for(final k in ['x','y','span','rs']){if(c[k] is! int)fail('موضع خلية غير صالح');}
      final x=c['x'] as int,y=c['y'] as int,w=c['span'] as int,r=c['rs'] as int;
      if(x<0||y<0||w<1||r<1||x+w>cols||y+r>h)fail('خلية خارج رأس الجدول');
      for(var dy=y;dy<y+r;dy++){for(var dx=x;dx<x+w;dx++){if(!occupied.add(dy*cols+dx))fail('خلايا متداخلة');}}
    }
    if(occupied.length!=cols*h)fail('رأس الجدول يحتوي فراغات غير معرّفة');
    cells(m).sort((a,b){final y=(a['y'] as int).compareTo(b['y'] as int);return y==0?(a['x'] as int).compareTo(b['x'] as int):y;});
    return m;
  }
  static Map<String,dynamic> validate(Object? raw){
    if(raw==null)return {};
    if(raw is! Map||raw.length>60)fail('قوالب القوائم غير صالحة');
    final result=<String,dynamic>{};
    for(final e in raw.entries){
      if(e.key is! String||(e.key as String).length>160||(e.key as String).split('|').length!=2||e.value is! Map)fail('معرف قالب غير صالح');
      result[e.key as String]=check(e.value as Map);
    }
    if(utf8.encode(jsonEncode(result)).length>512*1024)fail('حجم تعديلات رؤوس الجداول يتجاوز الحد');
    return result;
  }
  static Template apply(Template t,Map override){
    final m=check(override);
    if(m['cols']!=t.cols||m['h']!=t.h)fail('تغيرت أبعاد القالب الأصلي؛ استعد رأس الجدول قبل تعديله');
    return Template({'g':t.grade,'m':t.subject,'sourceG':t.sourceGrade,'sourceM':t.sourceSubject,'cols':t.cols,'h':t.h,'sourceRows':t.sourceRows,
      'cells':m['cells'],'nameCol':t.nameCol,'headerWeights':m['weights']});
  }
  static List<Template> applyAll(List<Template> originals,Object? raw){
    final overrides=validate(raw),ids=originals.map((t)=>t.id).toSet();
    if(overrides.keys.any((k)=>!ids.contains(k)))fail('قالب معدل غير موجود في المصدر');
    return [for(final t in originals)overrides.containsKey(t.id)?apply(t,overrides[t.id] as Map):t];
  }
  static String key(Map c)=>'${c['x']}:${c['y']}';
  static Map<String,dynamic> merge(Map raw,Set<String> selected){
    final m=check(raw),cs=cells(m),chosen=cs.where((c)=>selected.contains(key(c))).toList();
    if(chosen.length<2||chosen.length!=selected.length)fail('حدد خليتين أو أكثر');
    final x=chosen.map((c)=>c['x'] as int).reduce((a,b)=>a<b?a:b),y=chosen.map((c)=>c['y'] as int).reduce((a,b)=>a<b?a:b);
    final right=chosen.map((c)=>(c['x'] as int)+(c['span'] as int)).reduce((a,b)=>a>b?a:b),bottom=chosen.map((c)=>(c['y'] as int)+(c['rs'] as int)).reduce((a,b)=>a>b?a:b);
    final area=chosen.fold<int>(0,(n,c)=>n+(c['span'] as int)*(c['rs'] as int));
    if(area!=(right-x)*(bottom-y))fail('يجب أن تشكل الخلايا المحددة مستطيلاً كاملاً');
    final label=chosen.map((c)=>c['label'] as String).where((s)=>s.isNotEmpty).join('\\n');
    if(label.length>240)fail('النص المدمج طويل؛ اختصر عناوين الخلايا قبل الدمج');
    cs.removeWhere((c)=>selected.contains(key(c)));
    cs.add({'label':label,'dir':'','x':x,'y':y,'span':right-x,'rs':bottom-y});
    return check(m);
  }
  static Map<String,dynamic> split(Map raw,String selected){
    final m=check(raw),cs=cells(m),index=cs.indexWhere((c)=>key(c)==selected);
    if(index<0)fail('الخلية غير موجودة');
    final c=cs.removeAt(index),x=c['x'] as int,y=c['y'] as int;
    for(var dy=0;dy<(c['rs'] as int);dy++){for(var dx=0;dx<(c['span'] as int);dx++){
      cs.add({'label':dx==0&&dy==0?c['label']:'','dir':c['dir'],'x':x+dx,'y':y+dy,'span':1,'rs':1});
    }}
    return check(m);
  }
}
""",encoding='utf-8')
(root/'lib/qawaemi_header_editor.dart').write_text("""import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'native_preview/qawaemi/model.dart';
import 'native_preview/qawaemi/header_policy.dart';

class QawaemiHeaderEditor extends StatefulWidget{
  const QawaemiHeaderEditor({super.key,required this.initial});
  final Object? initial;
  @override State<QawaemiHeaderEditor> createState()=>_QawaemiHeaderEditorState();
}
class _QawaemiHeaderEditorState extends State<QawaemiHeaderEditor>{
  late Map<String,dynamic> overrides=QawaemiHeaders.validate(widget.initial);
  late final Future<List<Template>> source=load();
  Future<List<Template>> load()async{
    final raw=jsonDecode(await rootBundle.loadString('assets/qawaemi/templates.json')) as List;
    final rows=raw.map((r)=>Template(Map<String,dynamic>.from(r as Map))).toList();
    QawaemiHeaders.applyAll(rows,overrides);
    return rows;
  }
  String? selected;
  final chosen=<String>{};
  int column=0;
  String error='';
  final history=<Map<String,dynamic>>[],future=<Map<String,dynamic>>[];
  Map<String,dynamic> current(Template t)=>overrides.containsKey(t.id)?QawaemiHeaders.copy(overrides[t.id] as Map):QawaemiHeaders.original(t);
  void checkpoint(){history.add(QawaemiHeaders.copy(overrides));if(history.length>40)history.removeAt(0);future.clear();}
  void update(Template t,Map next){
    try{final checked=QawaemiHeaders.check(next);setState((){checkpoint();overrides[t.id]=checked;error='';chosen.clear();});}
    catch(e){setState(()=>error=e.toString());}
  }
  void undo(bool redo){
    final from=redo?future:history,to=redo?history:future;
    if(from.isEmpty)return;
    setState((){to.add(QawaemiHeaders.copy(overrides));overrides=from.removeLast();chosen.clear();error='';});
  }
  Future<void> edit(Template t,Map c)async{
    final draft=current(t),rows=QawaemiHeaders.cells(draft),id=QawaemiHeaders.key(c);
    final item=Map<String,dynamic>.of(rows.firstWhere((r)=>QawaemiHeaders.key(r)==id));
    final changed=await showDialog<Map<String,dynamic>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,refresh)=>AlertDialog(title:const Text('تحرير خلية الرأس'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
      TextFormField(initialValue:item['label'] as String,maxLength:240,maxLines:3,decoration:const InputDecoration(labelText:'عنوان الخلية'),onChanged:(v)=>item['label']=v),
      DropdownButtonFormField<String>(initialValue:item['dir'] as String,decoration:const InputDecoration(labelText:'اتجاه النص'),items:const [DropdownMenuItem(value:'',child:Text('أفقي')),DropdownMenuItem(value:'btLr',child:Text('عمودي من الأسفل')),DropdownMenuItem(value:'tbRl',child:Text('عمودي من الأعلى'))],onChanged:(v){if(v!=null)refresh(()=>item['dir']=v);}),
    ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(ctx,item),child:const Text('اعتماد الخلية'))])));
    if(changed==null||!mounted)return;
    rows[rows.indexWhere((r)=>QawaemiHeaders.key(r)==id)]=changed;
    update(t,draft);
  }
  void merge(Template t){try{update(t,QawaemiHeaders.merge(current(t),chosen));}catch(e){setState(()=>error=e.toString());}}
  void split(Template t){try{update(t,QawaemiHeaders.split(current(t),chosen.single));}catch(e){setState(()=>error=e.toString());}}
  void save(){try{Navigator.pop(context,QawaemiHeaders.validate(overrides));}catch(e){setState(()=>error=e.toString());}}
  Widget header(Template t,Map current){
    final weights=(current['weights'] as List).cast<num>(),xs=<double>[0];
    for(final w in weights){xs.add(xs.last+w*42);}
    final width=xs.last,height=t.h*58.0;
    return SingleChildScrollView(scrollDirection:Axis.horizontal,child:SizedBox(width:width,height:height,child:Stack(children:[
      for(final c in QawaemiHeaders.cells(current))
        Positioned(right:xs[c['x'] as int],top:(c['y'] as int)*58.0,width:xs[(c['x'] as int)+(c['span'] as int)]-xs[c['x'] as int],height:(c['rs'] as int)*58.0,
          child:InkWell(onTap:()=>setState((){final k=QawaemiHeaders.key(c);if(!chosen.add(k))chosen.remove(k);}),onLongPress:()=>edit(t,c),child:Container(decoration:BoxDecoration(color:chosen.contains(QawaemiHeaders.key(c))?Theme.of(context).colorScheme.primaryContainer:Theme.of(context).colorScheme.surfaceContainerHigh,border:Border.all(color:Theme.of(context).colorScheme.outline)),alignment:Alignment.center,padding:const EdgeInsets.all(2),child:Text(c['label'].toString(),maxLines:4,overflow:TextOverflow.ellipsis,textAlign:TextAlign.center,style:const TextStyle(fontSize:11))))),
    ])));
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('محرر خلايا قوائمي'),actions:[IconButton(tooltip:'تراجع',onPressed:history.isEmpty?null:()=>undo(false),icon:const Icon(Icons.undo)),IconButton(tooltip:'إعادة',onPressed:future.isEmpty?null:()=>undo(true),icon:const Icon(Icons.redo))]),body:FutureBuilder<List<Template>>(future:source,builder:(ctx,s){
    if(s.hasError)return Center(child:Text('تعذر تحميل القوالب: ${s.error}'));
    if(!s.hasData)return const Center(child:CircularProgressIndicator());
    final rows=s.data!,t=rows.firstWhere((t)=>t.id==selected,orElse:()=>rows.first),draft=current(t);
    final w=(draft['weights'] as List)[column.clamp(0,t.cols-1).toInt()] as num;
    return ListView(padding:const EdgeInsets.all(12),children:[
      const Text('تحرير هندسة رأس الجدول الأصلي. لا يُعاد ترتيب أعمدة الدرجات أو أرقام القيد أو أسماء التلاميذ. تُطبق الأبعاد والعناوين في معاينة قوائمي وPDF وWord وExcel.'),
      DropdownButtonFormField<String>(key:ValueKey(t.id),initialValue:t.id,isExpanded:true,decoration:const InputDecoration(labelText:'قالب الصف والمادة'),items:[for(final item in rows)DropdownMenuItem(value:item.id,child:Text(item.grade+' • '+item.subject,overflow:TextOverflow.ellipsis))],onChanged:(v){if(v!=null)setState((){selected=v;chosen.clear();column=0;error='';});}),
      Card(child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
        Text('${t.cols} عموداً • ${t.h} صفوف رأس • ${QawaemiHeaders.cells(draft).length} خلية'),
        const Text('انقر لتحديد الخلايا؛ اضغط مطولاً لتحرير عنوان خلية. مرّر أفقياً لمشاهدة الأعمدة.'),
        header(t,draft),
        Wrap(spacing:6,runSpacing:6,children:[
          OutlinedButton.icon(onPressed:chosen.length==1?()=>edit(t,QawaemiHeaders.cells(draft).firstWhere((c)=>QawaemiHeaders.key(c)==chosen.single)):null,icon:const Icon(Icons.edit),label:const Text('تحرير النص')),
          OutlinedButton.icon(onPressed:chosen.length>1?()=>merge(t):null,icon:const Icon(Icons.call_merge),label:const Text('دمج المحدد')),
          OutlinedButton.icon(onPressed:chosen.length==1?()=>split(t):null,icon:const Icon(Icons.call_split),label:const Text('تقسيم الخلية')),
          OutlinedButton.icon(onPressed:chosen.isEmpty?null:()=>setState(()=>chosen.clear()),icon:const Icon(Icons.clear),label:const Text('إلغاء التحديد')),
        ]),
      ]))),
      Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[
        DropdownButtonFormField<int>(key:ValueKey('column-'+t.id),initialValue:column.clamp(0,t.cols-1).toInt(),decoration:const InputDecoration(labelText:'العمود المراد تغيير عرضه'),items:[for(var i=0;i<t.cols;i++)DropdownMenuItem(value:i,child:Text('العمود ${i+1}'))],onChanged:(v){if(v!=null)setState(()=>column=v);}),
        ListTile(title:Text('عرض نسبي: '+w.toStringAsFixed(2)),subtitle:Slider(value:w.toDouble(),min:.4,max:8,divisions:76,onChanged:(v){
          final next=current(t);(next['weights'] as List)[column]=double.parse(v.toStringAsFixed(2));
          setState(()=>overrides[t.id]=next);
        },onChangeStart:(_)=>checkpoint(),onChangeEnd:(_)=>setState(()=>error=''))),
      ]))),
      OutlinedButton.icon(onPressed:overrides.containsKey(t.id)?()=>setState((){checkpoint();overrides.remove(t.id);chosen.clear();}):null,icon:const Icon(Icons.restore),label:const Text('استعادة هذا القالب الأصلي')),
      if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
      FilledButton.icon(onPressed:save,icon:const Icon(Icons.save),label:Text('حفظ تعديلات ${overrides.length} قالب في المسودة')),
    ]);
  }));
}
""",encoding='utf-8')
canvas_patch('lib/native_preview/qawaemi/model.dart',"  final String grade,subject,sourceGrade,sourceSubject; final int cols,h,sourceRows; final List<Cell> cells;","  final String grade,subject,sourceGrade,sourceSubject; final int cols,h,sourceRows; final List<Cell> cells;\n  final int? fixedNameCol;\n  final List<double>? fixedWeights;")
canvas_patch('lib/native_preview/qawaemi/model.dart',"sourceRows=j['sourceRows'] as int,cells=","sourceRows=j['sourceRows'] as int,fixedNameCol:j['nameCol'] as int?,fixedWeights:(j['headerWeights'] as List?)?.map((v)=>(v as num).toDouble()).toList(),cells=".replace('fixedNameCol:','fixedNameCol=').replace('fixedWeights:','fixedWeights='))
canvas_patch('lib/native_preview/qawaemi/model.dart',"int get nameCol => cells.firstWhere","int get nameCol => fixedNameCol??cells.firstWhere")
canvas_patch('lib/native_preview/qawaemi/model.dart',"List<double> get weights => List<double>.generate","List<double> get weights => fixedWeights??List<double>.generate")
canvas_patch('lib/local_functional.dart',"import 'native_preview/bell/domain.dart' as bell;","import 'native_preview/bell/domain.dart' as bell;\nimport 'native_preview/qawaemi/header_policy.dart';")
canvas_patch('lib/local_functional.dart',"keys(listDefaults.keys);number('count'","keys([...listDefaults.keys,'templateOverrides']);if(map.containsKey('templateOverrides'))map['templateOverrides']=QawaemiHeaders.validate(map['templateOverrides']);number('count'")
canvas_patch('lib/local_functional.dart',"static Map<String,String> paperValues(Object? raw)=>read('lists',raw).map","static Map<String,String> paperValues(Object? raw)=>(read('lists',raw)..remove('templateOverrides')).map")
canvas_patch('lib/native_preview/qawaemi/main.dart',"import 'model.dart';","import 'model.dart';\nimport 'header_policy.dart';")
canvas_patch('lib/native_preview/qawaemi/main.dart',"originals=List.of(templates);await store.init();","originals=QawaemiHeaders.applyAll(templates,LocalFunctional.read('lists',widget.design[LocalFunctional.key])['templateOverrides']);await store.init();")
canvas_patch('lib/functional_workbench.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'qawaemi_header_editor.dart';")
canvas_patch('lib/functional_workbench.dart',"  Future<void> parameters()async{","""  Future<void> listHeaders()async{
    final local=LocalFunctional.read('lists',draft[LocalFunctional.key]);
    final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>QawaemiHeaderEditor(initial:local['templateOverrides'])));
    if(next!=null&&mounted)setLocal({...local,'templateOverrides':next});
  }
  Future<void> parameters()async{""")
canvas_patch('lib/functional_workbench.dart',"      if(scope=='lists'||scope=='questions')entry(Icons.settings,","      if(scope=='lists')entry(Icons.table_chart_outlined,'تحرير خلايا رؤوس القوائم','دمج وتقسيم وعناوين واتجاه النص وعرض الأعمدة؛ يستخدم القوالب الأصلية',listHeaders),\n      if(scope=='lists'||scope=='questions')entry(Icons.settings,")
(root/'test/qawaemi_header_policy_test.dart').write_text("""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:flutter/services.dart';
import 'package:archive/archive.dart';
import 'package:xml/xml.dart';
import '../lib/local_functional.dart';
import '../lib/native_preview/qawaemi/header_policy.dart';
import '../lib/native_preview/qawaemi/model.dart';
import '../lib/native_preview/qawaemi/exports.dart';
import '../lib/native_preview/qawaemi/paper.dart';

void main(){
 TestWidgetsFlutterBinding.ensureInitialized();
 test('all 51 bundled source templates have valid, non-overlapping full header coverage',()async{
   final rows=jsonDecode(await rootBundle.loadString('assets/qawaemi/templates.json')) as List;
   expect(rows.length,51);
   for(final raw in rows){final t=Template(Map<String,dynamic>.from(raw as Map));final m=QawaemiHeaders.check(QawaemiHeaders.original(t));expect(QawaemiHeaders.apply(t,m).nameCol,t.nameCol);}
 });
 test('header merge and split preserve body identities and appear in original Office exports',(){
   final t=Template({'g':'الأول','m':'الرياضيات','sourceG':'الأول','sourceM':'الرياضيات','cols':4,'h':2,'sourceRows':20,
     'cells':[{'label':'ت','dir':'','x':0,'y':0,'span':1,'rs':2},{'label':'اسم التلميذ','dir':'','x':1,'y':0,'span':1,'rs':2},
       for(var y=0;y<2;y++)for(var x=2;x<4;x++){'label':'درجة ${x} ${y}','dir':'','x':x,'y':y,'span':1,'rs':1}]});
   final original=QawaemiHeaders.original(t);
   final merged=QawaemiHeaders.merge(original,{'2:0','3:0','2:1','3:1'});
   final m=QawaemiHeaders.apply(t,merged);
   expect(m.nameCol,t.nameCol);expect(m.cols,t.cols);expect(m.cells.length,3);
   expect(QawaemiHeaders.cells(original).length,6);
   final split=QawaemiHeaders.split(merged,'2:0');
   expect(QawaemiHeaders.cells(split).length,6);
   expect(()=>QawaemiHeaders.merge(original,{'2:0','3:1'}),throwsFormatException);
   final policy=LocalFunctional.read('lists',{'templateOverrides':{t.id:merged}});
   expect(LocalFunctional.paperValues(policy).containsKey('templateOverrides'),false);
   final restored=QawaemiHeaders.applyAll([t],LocalFunctional.read('lists',jsonDecode(jsonEncode(policy)))['templateOverrides']).single;
   final values=defaults()..addAll({'grade':'الأول','subject':'الرياضيات','names':'١ | تلميذ'});
   final p=fittedPages(restored,values,{});
   expect(p.first.value(0,1),'تلميذ');
   final word=ZipDecoder().decodeBytes(makeDocx(p));
   final xlsx=ZipDecoder().decodeBytes(makeXlsx(p));
   final w=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
   expect(w.descendants.whereType<XmlElement>().any((e)=>e.name.local=='gridSpan'&&e.getAttribute('w:val')=='2'),true);
   final x=XmlDocument.parse(utf8.decode(xlsx.files.firstWhere((f)=>f.name=='xl/worksheets/sheet1.xml').content as List<int>));
   expect(x.descendants.whereType<XmlElement>().any((e)=>e.name.local=='mergeCell'&&e.getAttribute('ref')=='C5:D6'),true);
 });
}
""",encoding='utf-8')
print('Studio: native Qawaemi header editing, safe merge/split and widths applied to original renderer and exporters.')


# Expand the original Sajli calculation policy without rewriting saved scores.
# Missing required examinations remain incomplete; exempt/absent handling is
# explicit, opt-in and confined to the manager's isolated local preview.
canvas_patch('lib/local_functional.dart',"'exam':1,'rounding':'nearest'};","'exam':1,'rounding':'nearest','missingMonthly':'strict','absentAsZero':false,'passPercent':50,'showOutcome':false};")
canvas_patch('lib/local_functional.dart',"        choice('rounding',['nearest','floor','decimal']);","        choice('rounding',['nearest','floor','decimal']);choice('missingMonthly',['strict','exemptOnly','available']);boolean('absentAsZero');boolean('showOutcome');number('passPercent',1,100);")
canvas_patch('lib/local_functional.dart',"if(policy.containsKey('rounding'))data['rounding']=policy['rounding'];}","for(final k in ['rounding','missingMonthly','absentAsZero','passPercent','showOutcome']){if(policy.containsKey(k))data[k]=policy[k];}}")
canvas_patch('preview_modules/sajli/lib/records.dart',"""    List<num?> group(String label) => periods
        .where((p) => p['section'] == label)
        .map((p) => score(id, subject, p['key'].toString()))
        .toList();
    num? mean(String label) {
      final values = group(label);
      return weighted(values, List<num>.filled(values.length, 1));
    }""","""    num? effectiveScore(String period){
      if(data['absentAsZero']==true&&gradeStatus(id,subject,period)=='absent')return 0;
      return score(id,subject,period);
    }
    List<num?> group(String label) => periods
        .where((p) => p['section'] == label)
        .map((p) => effectiveScore(p['key'].toString()))
        .toList();
    num? mean(String label) {
      final mode=data['missingMonthly']??'strict';
      final values=<num?>[];
      for(final p in periods.where((p)=>p['section']==label)){
        final key=p['key'].toString(),value=effectiveScore(key);
        if(mode=='exemptOnly'&&gradeStatus(id,subject,key)=='exempt')continue;
        if(mode=='available'&&value==null)continue;
        values.add(value);
      }
      return weighted(values, List<num>.filled(values.length, 1));
    }""")
canvas_patch('preview_modules/sajli/lib/records.dart',"  List<({String period, double? percent, int count})> trend(","""  String annualOutcome(String id,String subject){
    final value=annual(id,subject).finalGrade;
    if(value==null)return 'غير مكتمل';
    final configured=data['passPercent'];
    final threshold=configured is num&&configured.isFinite&&configured>0&&configured<=100?configured:50;
    return value/maximum(subject)*100>=threshold?'ناجح':'دون حد النجاح';
  }

  List<({String period, double? percent, int count})> trend(""")
canvas_patch('preview_modules/sajli/lib/report_data.dart',"            'الدرجة النهائية',","            'الدرجة النهائية',\n            if(records.data['showOutcome']==true)'النتيجة وفق القاعدة',")
canvas_patch('preview_modules/sajli/lib/report_data.dart',"              number(a.finalGrade),","              number(a.finalGrade),\n              if(records.data['showOutcome']==true)records.annualOutcome(id(s),subject),")
(root/'lib/record_policy_trial.dart').write_text("""import 'package:flutter/material.dart';
import 'package:sajli/records.dart' as native;
import 'local_functional.dart';

class RecordPolicyTrial extends StatefulWidget{
  const RecordPolicyTrial({super.key,required this.policy});
  final Map<String,dynamic> policy;
  @override State<RecordPolicyTrial> createState()=>_RecordPolicyTrialState();
}
class _RecordPolicyTrialState extends State<RecordPolicyTrial>{
  final scores=[60,70,75,80,90,85];
  final statuses=List<String>.filled(6,'score');
  static const labels=['درجة أولى للفصل الأول','درجة ثانية للفصل الأول','نصف السنة','درجة أولى للفصل الثاني','درجة ثانية للفصل الثاني','الامتحان النهائي'];
  @override Widget build(BuildContext context){
    Widget result;
    try{
      const subject='الرياضيات';
      final data=<String,dynamic>{'subjects':[subject],'periods':[for(var i=0;i<6;i++){'key':'p$i','section':native.groups[const [0,0,1,2,2,3][i]]}],'grades':<String,dynamic>{}};
      final records=native.Records(data);
      LocalFunctional.applyRecords(data,widget.policy);
      for(var i=0;i<scores.length;i++){
        final status=statuses[i];
        records.setScore('test',subject,'p$i',status=='missing'?null:scores[i]);
        if(status=='absent'||status=='exempt')records.setGradeStatus('test',subject,'p$i',status);
      }
      final a=records.annual('test',subject);
      String fmt(num? v)=>v==null?'غير مكتمل':native.arabicDigits(native.numText(v));
      result=Column(children:[for(final e in {'معدل الفصل الأول':a.first,'نصف السنة':a.mid,'معدل الفصل الثاني':a.second,'السعي':a.effort,'الامتحان النهائي':a.exam,'الدرجة النهائية':a.finalGrade}.entries)ListTile(dense:true,title:Text(e.key),trailing:Text(fmt(e.value),style:const TextStyle(fontWeight:FontWeight.bold))),Text(records.annualOutcome('test',subject),style:Theme.of(context).textTheme.titleMedium)]);
    }catch(e){result=Text(e.toString(),style:TextStyle(color:Theme.of(context).colorScheme.error));}
    return Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      Text('اختبار محرك الدرجات الأصلي',style:Theme.of(context).textTheme.titleMedium),
      const Text('درجات تجريبية من ١٠٠؛ غيّرها أو اختر غائباً أو معفى أو غير مدخل. تتغير النتيجة مباشرة دون المساس بالسجلات.'),
      for(var i=0;i<labels.length;i++)ExpansionTile(key:PageStorageKey('trial-$i'),title:Text(labels[i]),subtitle:Text(statuses[i]=='score'?native.arabicDigits(scores[i].toString()):const {'absent':'غائب','exempt':'معفى','missing':'غير مدخل'}[statuses[i]]??''),children:[
        DropdownButtonFormField<String>(initialValue:statuses[i],decoration:const InputDecoration(labelText:'حالة الدرجة'),items:const [DropdownMenuItem(value:'score',child:Text('درجة')),DropdownMenuItem(value:'absent',child:Text('غائب')),DropdownMenuItem(value:'exempt',child:Text('معفى')),DropdownMenuItem(value:'missing',child:Text('غير مدخل'))],onChanged:(v){if(v!=null)setState(()=>statuses[i]=v);}),
        if(statuses[i]=='score')Slider(min:0,max:100,divisions:100,value:scores[i].toDouble(),label:scores[i].toString(),onChanged:(v)=>setState(()=>scores[i]=v.round())),
      ]),
      const Divider(),result,
    ])));
  }
}
""",encoding='utf-8')
canvas_patch('lib/functional_workbench.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'record_policy_trial.dart';")
canvas_patch('lib/functional_workbench.dart',"choices('rounding','طريقة التقريب',{'nearest':'أقرب عدد صحيح','floor':'نزولاً','decimal':'منزلة عشرية'})]","choices('rounding','طريقة التقريب',{'nearest':'أقرب عدد صحيح','floor':'نزولاً','decimal':'منزلة عشرية'}),choices('missingMonthly','الدرجات الشهرية الناقصة',{'strict':'لا تحتسب المعدل قبل اكتمالها','exemptOnly':'استبعاد المعفى فقط','available':'احتساب الدرجات المتاحة (تجريبي)'}),flag('absentAsZero','احتساب الغياب صفراً بدلاً من درجة ناقصة'),number('passPercent','حد النجاح النسبي (٪)',1,100),flag('showOutcome','إظهار نتيجة القاعدة في التقرير السنوي'),RecordPolicyTrial(policy:values)]")
(root/'test/sajli_policy_trial_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:sajli/records.dart' as native;
import '../lib/local_functional.dart';

void main(){
 test('native record policies change only computation, not saved marks',(){
   final data=<String,dynamic>{'subjects':['رياضيات'],'periods':[for(var i=0;i<5;i++){'key':'p$i','section':native.groups[const [0,0,1,2,3][i]]}],'grades':<String,dynamic>{}};
   final r=native.Records(data);
   for(var i=0;i<5;i++){r.setScore('1','رياضيات','p$i',[60,90,80,70,90][i]);}
   r.setGradeStatus('1','رياضيات','p1','exempt');
   expect(r.annual('1','رياضيات').finalGrade,isNull);
   LocalFunctional.applyRecords(data,{'missingMonthly':'exemptOnly','passPercent':90,'showOutcome':true});
   expect(r.annual('1','رياضيات').first,60);
   expect(r.annual('1','رياضيات').finalGrade,80);
   expect(r.annualOutcome('1','رياضيات'),'دون حد النجاح');
   expect((data['grades'] as Map)['1']['رياضيات']['p1'],90);
   r.setGradeStatus('1','رياضيات','p1','absent');
   expect(r.annual('1','رياضيات').finalGrade,isNull);
   LocalFunctional.applyRecords(data,{'absentAsZero':true,'passPercent':50});
   expect(r.annual('1','رياضيات').first,30);
   expect(r.annualOutcome('1','رياضيات'),'ناجح');
   r.setScore('1','رياضيات','p4',null);
   expect(r.annual('1','رياضيات').finalGrade,isNull);
   expect(r.annualOutcome('1','رياضيات'),'غير مكتمل');
   expect(()=>LocalFunctional.read('records',{'passPercent':0}),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: original Sajli grade engine and annual report now consume explicit absence/exemption and threshold policy, with live isolated test.')


# Unified live original-screen appearance workspace. Retain the native
# Navigator and form state while changing general properties or individual
# controls. The synthetic demo card is not rendered for any of the eight scopes.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"class NativeElementScope extends InheritedNotifier<NativeElementController>{","""class LiveDesignScope extends InheritedNotifier<ValueNotifier<bool>>{
  const LiveDesignScope({super.key,required ValueNotifier<bool> changes,required super.child}):super(notifier:changes);
  static bool? dark(BuildContext context)=>context.dependOnInheritedWidgetOfExactType<LiveDesignScope>()?.notifier?.value;
}

class NativeElementScope extends InheritedNotifier<NativeElementController>{""")
# Use a ChangeNotifier that emits even when the brightness hasn't changed.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"class LiveDesignScope extends InheritedNotifier<ValueNotifier<bool>>{","""class LiveDesignChanges extends ValueNotifier<bool>{
  LiveDesignChanges(super.value);
  void refresh()=>notifyListeners();
}
class LiveDesignScope extends InheritedNotifier<ValueNotifier<bool>>{""")
# Keep one section-local preview state; all five embedded MaterialApp roots
# subscribe to the same appearance change notification. No key/reset trick.
canvas_patch('lib/native_preview/qawaemi/main.dart',"themeMode:themeOverride??(darkOverride==null?mode:(darkOverride!?ThemeMode.dark:ThemeMode.light))","themeMode:themeOverride??((LiveDesignScope.dark(_)??darkOverride)==null?mode:((LiveDesignScope.dark(_)??darkOverride)==true?ThemeMode.dark:ThemeMode.light))".replace('LiveDesignScope.dark(_)','LiveDesignScope.dark(context)'))
# The original ExamApp uses a ValueListenableBuilder; dependency belongs
# to its own context, which also causes it to rebuild on appearance updates.
canvas_patch('lib/native_preview/qawaemi/main.dart',"builder:(_,mode,__)=>MaterialApp(","builder:(context,mode,__)=>MaterialApp(")
canvas_patch('lib/native_preview/asilati/main.dart',"themeMode:(widget.darkOverride??(widget.store.data['dark']==true))?ThemeMode.dark:ThemeMode.light","themeMode:(LiveDesignScope.dark(c)??widget.darkOverride??(widget.store.data['dark']==true))?ThemeMode.dark:ThemeMode.light")
canvas_patch('lib/native_preview/khattati/planner.dart',"themeMode: (widget.darkOverride??(state['dark'] == true)) ? ThemeMode.dark : ThemeMode.light","themeMode: (LiveDesignScope.dark(context)??widget.darkOverride??(state['dark'] == true)) ? ThemeMode.dark : ThemeMode.light")
# Sajli and library compute a single theme in build. Their root build must
# depend on the inherited notifier even when the day/night setting is unchanged.
def live_root(name,old,new):
    p=root/name;s=p.read_text(encoding='utf-8')
    assert s.count(old)==1,'Live design root anchor '+name
    if "import 'package:madrasati_cards/native_element.dart';" not in s:
        s=s.replace("import 'package:flutter/material.dart';","import 'package:flutter/material.dart';\nimport 'package:madrasati_cards/native_element.dart';",1)
    p.write_text(s.replace(old,new,1),encoding='utf-8')
live_root('preview_modules/sajli/lib/main.dart',"  bool get dark =>\n      widget.darkOverride ??","  bool? liveDark;\n  bool get dark =>\n      liveDark ?? widget.darkOverride ??")
canvas_patch('preview_modules/sajli/lib/main.dart',"    final foreground = dark ? const Color(0xfff0eaf3)","    liveDark=LiveDesignScope.dark(context);\n    final foreground = dark ? const Color(0xfff0eaf3)")
# Read brightness from the inherited scope at build time, not in initState.
live_root('preview_modules/library/lib/user/user_library_app.dart',"  bool get _dark => widget.darkOverride ?? _storedDark;","  bool? liveDark;\n  bool get _dark => liveDark ?? widget.darkOverride ?? _storedDark;")
canvas_patch('preview_modules/library/lib/user/user_library_app.dart',"    final theme = ThemeData(","    liveDark=LiveDesignScope.dark(context);\n    final theme = ThemeData(")
# Ensure all roots that now depend on LiveDesignScope have its import.
for name in ['lib/native_preview/qawaemi/main.dart','lib/native_preview/asilati/main.dart','lib/native_preview/khattati/planner.dart']:
    p=root/name;s=p.read_text(encoding='utf-8')
    if "import 'package:madrasati_cards/native_element.dart';" not in s:
        assert s.count("import 'package:flutter/material.dart';")==1
        p.write_text(s.replace("import 'package:flutter/material.dart';","import 'package:flutter/material.dart';\nimport 'package:madrasati_cards/native_element.dart';",1),encoding='utf-8')

# The shared preview uses a getter for live theme metadata rather than the
# stale map captured during async catalog loading.
canvas_patch('lib/native_preview/native_section.dart',"this.sharedEditor});","this.sharedEditor,this.liveAppearance,this.designWorkspace=false,this.onDesignPanel});")
canvas_patch('lib/native_preview/native_section.dart',"  final NativeElementController? sharedEditor;","""  final NativeElementController? sharedEditor;
  final Map<String,dynamic> Function()? liveAppearance;
  final bool designWorkspace;
  final VoidCallback? onDesignPanel;
  Map<String,dynamic> get currentAppearance=>liveAppearance?.call()??appearance;""")
# Actual navigation can still execute original callbacks; the editing mode
# is not turned on by force when browsing a nested tool.
p=root/'lib/native_preview/native_section.dart'
s=p.read_text(encoding='utf-8')
s=s.replace("AppearanceDesign.theme(redesigned,widget.appearance,widget.scope)","AppearanceDesign.theme(redesigned,widget.currentAppearance,widget.scope)")
s=s.replace("AppearanceDesign.component(widget.appearance,'records','typography')","AppearanceDesign.component(widget.currentAppearance,'records','typography')")
s=s.replace("appearance:widget.appearance,sharedEditor:editor","appearance:widget.appearance,liveAppearance:widget.liveAppearance,sharedEditor:editor")
# The three root widgets without a MaterialApp inherit this actual theme.
s=s.replace("return snapshot.data!;","return Theme(data:AppearanceDesign.theme(Theme.of(context),widget.currentAppearance,widget.scope),child:snapshot.data!);")
# Don't let native nested pop accidentally exit the outer draft workspace.
s=s.replace("appBar:AppBar(title:Text(NativeActions.targets[","appBar:AppBar(automaticallyImplyLeading:!widget.designWorkspace,title:Text(NativeActions.targets[")
s=s.replace("IconButton(tooltip:'إغلاق المعاينة',onPressed:()=>Navigator.of(context).pop(),icon:const Icon(Icons.close))","if(!widget.designWorkspace)IconButton(tooltip:'إغلاق المعاينة',onPressed:()=>Navigator.of(context).pop(),icon:const Icon(Icons.close))")
# The existing edit-mode/undo/index strip is replaced only in the embedded
# workspace. Read-only previews and all current route tests retain their UI.
assert "widget.currentAppearance" in s and "automaticallyImplyLeading:!widget.designWorkspace" in s
p.write_text(s,encoding='utf-8')

# A full-document appearance editor remains the transaction owner.
# One persistent live preview sits above a collapsible color-coded control
# sheet. The original home card configuration keeps its existing editor.
canvas_patch('lib/appearance_editor.dart',"import 'preview_design_tokens.dart';","import 'preview_design_tokens.dart';\nimport 'native_preview/native_section.dart';\nimport 'package:madrasati_cards/native_element.dart';")
canvas_patch('lib/appearance_editor.dart',"required this.scope});","required this.scope,this.repo='',this.branch='main'});")
canvas_patch('lib/appearance_editor.dart',"  final String scope;","  final String scope,repo,branch;")
canvas_patch('lib/appearance_editor.dart',"  int sampleDestination=0;","""  int sampleDestination=0;
  bool panel=false;
  late final LiveDesignChanges live=LiveDesignChanges(dark);
  bool get native=>DesignContract.nativeTargets.contains(widget.scope);
  late final Map<String,dynamic> sectionSettings=AppearanceDesign.clone((widget.document['sections'] as Map?)?[widget.scope] as Map? ?? {});
  late final Map<String,dynamic> sectionTree=AppearanceDesign.clone(widget.document['sections'] as Map? ?? {});
  late final Widget nativePreview=NativeSectionPreview(
    scope:widget.scope,settings:sectionSettings,sections:sectionTree,dark:dark,repo:widget.repo,branch:widget.branch,
    appearance:profile,liveAppearance:()=>profile,designWorkspace:true,
    elementAppearance:individual,onElementAppearanceChanged:changeElements,
  );
  void changeElements(Map<String,dynamic> next){
    final checked=AppearanceDesign.readElements(next);
    change(()=>doc['elementAppearance']=checked);
  }
  @override void dispose(){live.dispose();super.dispose();}
  Color get sectionColor=>const {'schedule':Color(0xff356bd3),'records':Color(0xff168d73),'library':Color(0xffa66e20),'lists':Color(0xff8056c5),'questions':Color(0xffb74772),'khattati':Color(0xff168391),'notifications':Color(0xffb65e2c),'schoolTools':Color(0xff547eab)}[widget.scope]??const Color(0xff176b59);
  static const controlIcons={'button':Icons.touch_app_outlined,'input':Icons.edit_note,'dropdown':Icons.arrow_drop_down_circle_outlined,'dialog':Icons.chat_bubble_outline,'appBar':Icons.web_asset_outlined,'navigation':Icons.space_dashboard_outlined,'drawer':Icons.menu_open,'typography':Icons.text_fields,'card':Icons.dashboard_outlined};
  static const controlColors=[Color(0xff356bd3),Color(0xff168d73),Color(0xff8056c5),Color(0xffb74772),Color(0xffa66e20),Color(0xff168391),Color(0xffb65e2c),Color(0xff547eab),Color(0xff176b59)];
  void changeBrightness(){
    setState(()=>dark=!dark);
    live.value=dark;
  }
  void notifyLive(){if(native)live.refresh();}
""")
canvas_patch('lib/appearance_editor.dart',"void change(VoidCallback f){setState((){undo.add(jsonEncode(doc));if(undo.length>100)undo.removeAt(0);redo.clear();f();});}","void change(VoidCallback f){setState((){undo.add(jsonEncode(doc));if(undo.length>100)undo.removeAt(0);redo.clear();f();});notifyLive();}")
canvas_patch('lib/appearance_editor.dart',"doc=Map<String,dynamic>.from(jsonDecode(from.removeLast()) as Map);});}","doc=Map<String,dynamic>.from(jsonDecode(from.removeLast()) as Map);});notifyLive();}")
# The original per-element editor has its own undo history. Synchronize
# the controller after the document-level undo so no stale overrides survive.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"  Map<String,dynamic> get snapshot=>_copy(_styles);","""  Map<String,dynamic> get snapshot=>_copy(_styles);
  void syncExternal(Map<String,dynamic> incoming){
    if(jsonEncode(incoming)==jsonEncode(_styles))return;
    _styles=_copy(incoming);_undo.clear();_redo.clear();notifyListeners();
  }""")
canvas_patch('lib/native_preview/native_section.dart',"this.designWorkspace=false,this.onDesignPanel});","this.designWorkspace=false,this.onDesignPanel,this.liveElements});")
canvas_patch('lib/native_preview/native_section.dart',"  final VoidCallback? onDesignPanel;","  final VoidCallback? onDesignPanel;\n  final Map<String,dynamic> Function()? liveElements;")
# Sync when live changes reach the controller, after this frame, not during
# build. NativeElementController's own history remains coherent.
canvas_patch('lib/native_preview/native_section.dart',"  @override Widget build(BuildContext context)=>NativeElementScope(controller:editor,child:Scaffold(","""  @override Widget build(BuildContext context){
    LiveDesignScope.dark(context);
    if(widget.liveElements!=null&&widget.sharedEditor==null){
      WidgetsBinding.instance.addPostFrameCallback((_){if(mounted)editor.syncExternal(widget.liveElements!());});
    }
    return NativeElementScope(controller:editor,child:Scaffold(""")
p=root/'lib/native_preview/native_section.dart'
s=p.read_text(encoding='utf-8')
assert s.endswith("  ));\n}\n")
p.write_text(s[:-len("  ));\n}\n")]+"  ));\n  }\n}\n",encoding='utf-8')
canvas_patch('lib/appearance_editor.dart',"elementAppearance:individual,onElementAppearanceChanged:changeElements,","elementAppearance:individual,liveElements:()=>individual,onElementAppearanceChanged:changeElements,")
# General card theme properties are applied to actual Card widgets, not
# solely to the older manager-created PreviewStyledCard.
canvas_patch('lib/appearance_design.dart',"    final navForeground=foreground(n),navIcon=number(n,'iconSize');","""    final navForeground=foreground(n),navIcon=number(n,'iconSize');
    final card=component(profile,scope,'card');
    final cardShape=RoundedRectangleBorder(borderRadius:BorderRadius.circular(number(card,'radius')??20),side:BorderSide(color:color(card,'border')??Colors.transparent,width:number(card,'borderWidth')??1));""")
canvas_patch('lib/appearance_design.dart',"    return base.copyWith(\n      filledButtonTheme:","""    return base.copyWith(
      cardTheme:card.isEmpty?null:base.cardTheme.copyWith(color:color(card,'background'),shape:cardShape,elevation:number(card,'blur')==null?null:(number(card,'blur')!/4).clamp(0,10).toDouble(),shadowColor:color(card,'shadow'),margin:number(card,'margin')==null?null:EdgeInsets.all(number(card,'margin')!)),
      filledButtonTheme:""")
# All section controls are grouped into a real, colorful toolbar. The
# existing control methods, clipboard, icon search and ordering are reused.
canvas_patch('lib/appearance_editor.dart',"  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('التصميم')","""  Widget propertyPanel(){
    final selected=element==null?part:'element:$element';
    return ListView(padding:const EdgeInsets.fromLTRB(12,6,12,12),children:[
      Row(children:[Icon(Icons.palette_outlined,color:sectionColor),const SizedBox(width:8),Expanded(child:Text('خصائص التصميم',style:Theme.of(context).textTheme.titleMedium)),IconButton(tooltip:'طي لوحة الخصائص',onPressed:()=>setState(()=>panel=false),icon:const Icon(Icons.expand_more))]),
      Wrap(spacing:7,runSpacing:6,children:[for(final entry in AppearanceDesign.components.entries)
        ChoiceChip(
          avatar:Icon(controlIcons[entry.key],size:17,color:element==null&&part==entry.key?Colors.white:controlColors[AppearanceDesign.components.keys.toList().indexOf(entry.key)]),
          selected:element==null&&part==entry.key,label:Text(entry.value,style:TextStyle(color:element==null&&part==entry.key?Colors.white:null)),
          selectedColor:controlColors[AppearanceDesign.components.keys.toList().indexOf(entry.key)],showCheckmark:false,
          onSelected:(_)=>setState((){part=entry.key;element=null;}),
        )]),
      if(cards.isNotEmpty)Padding(padding:const EdgeInsets.symmetric(vertical:8),child:DropdownButtonFormField<String>(key:ValueKey(selected),initialValue:element==null?'':element,decoration:const InputDecoration(labelText:'بطاقات القسم المخصصة'),isExpanded:true,items:[const DropdownMenuItem(value:'',child:Text('خصائص المجموعة')),for(final c in cards)DropdownMenuItem(value:c['id'] as String,child:Text(c['title'].toString()))],onChanged:(v)=>setState((){element=v==null||v.isEmpty?null:v;if(element!=null)part='card';}))),
      Card(color:Color.alphaBlend(sectionColor.withValues(alpha:.10),Theme.of(context).colorScheme.surface),child:Padding(padding:const EdgeInsets.all(8),child:Wrap(spacing:6,runSpacing:6,children:[
        OutlinedButton.icon(onPressed:(){clipboard=AppearanceDesign.clone(values);clipboardType=type;clipboardIdentity=element==null?null:AppearanceDesign.cardStyle(allCards.firstWhere((c)=>c['id']==element));setState((){});},icon:const Icon(Icons.copy),label:const Text('نسخ')),
        OutlinedButton.icon(onPressed:clipboard==null||clipboardType!=type?null:(){setValues(AppearanceDesign.clone(clipboard!));if(element!=null&&clipboardIdentity!=null)pasteIdentity();},icon:const Icon(Icons.paste),label:const Text('لصق')),
        OutlinedButton.icon(onPressed:()=>setValues({}),icon:const Icon(Icons.restore),label:const Text('استعادة الأصل')),
        if(element!=null)OutlinedButton(onPressed:()=>change((){final c=allCards.firstWhere((c)=>c['id']==element);final old=AppearanceDesign.readOrigins(doc['appearanceOrigins'])[element];if(old is Map)AppearanceDesign.applyCardStyle(c,old);}),child:const Text('استعادة الهوية')),
      ]))),
      for(final k in AppearanceDesign.fields[type]!)Card(margin:const EdgeInsets.only(bottom:6),color:Theme.of(context).colorScheme.surfaceContainerLow,child:control(k)),
      if(element!=null)iconLibrary(),
      if(part=='drawer'&&element==null)reorder(true),
      if(part=='card'&&element==null)reorder(false),
    ]);
  }
  Widget nativeDesign(BuildContext context)=>Scaffold(
    appBar:AppBar(title:Text('Studio • ${targetLabels[widget.scope]??widget.scope}',maxLines:1,overflow:TextOverflow.ellipsis),actions:[
      IconButton(tooltip:'تراجع عن تعديل التصميم',onPressed:undo.isEmpty?null:()=>history(true),icon:const Icon(Icons.undo)),
      IconButton(tooltip:'إعادة تعديل التصميم',onPressed:redo.isEmpty?null:()=>history(false),icon:const Icon(Icons.redo)),
      IconButton(tooltip:'تبديل إضاءة المعاينة',onPressed:changeBrightness,icon:const Icon(Icons.contrast)),
    ]),
    body:Column(children:[
      Material(color:Color.alphaBlend(sectionColor.withValues(alpha:.15),Theme.of(context).colorScheme.surface),child:Padding(padding:const EdgeInsets.symmetric(horizontal:12,vertical:7),child:Row(children:[
        Icon(Icons.dashboard_customize,color:sectionColor),const SizedBox(width:8),const Expanded(child:Text('الشاشة الأصلية • اختر عناصرها مباشرة',maxLines:2)),TextButton.icon(onPressed:()=>setState(()=>panel=!panel),icon:Icon(panel?Icons.fullscreen:Icons.tune),label:Text(panel?'ملء الشاشة':'الخصائص')),
      ]))),
      Expanded(flex:panel?5:10,child:LiveDesignScope(changes:live,child:Builder(builder:(context){
        final darkNow=LiveDesignScope.dark(context)??dark;
        final base=ThemeData(useMaterial3:true,colorScheme:ColorScheme.fromSeed(seedColor:sectionColor,brightness:darkNow?Brightness.dark:Brightness.light));
        return Theme(data:base,child:nativePreview);
      }))),
      if(panel)...[const Divider(height:1),Expanded(flex:5,child:propertyPanel())],
    ]),
    bottomNavigationBar:SafeArea(child:Padding(padding:const EdgeInsets.fromLTRB(12,4,12,8),child:FilledButton.icon(onPressed:save,icon:const Icon(Icons.save),label:const Text('حفظ تصميم القسم في المسودة')))),
  );
  @override Widget build(BuildContext context)=>native?nativeDesign(context):Scaffold(appBar:AppBar(title:const Text('التصميم')""")
# Do not open the generic sample page from either parent entry point.
canvas_patch('lib/section_preview.dart',"AppearanceEditor(document:document,scope:scope)","AppearanceEditor(document:document,scope:scope,repo:widget.repo,branch:widget.branch)")
canvas_patch('lib/studio.dart',"AppearanceEditor(document:copyMap(jsonDecode(before) as Map),scope:scope)","AppearanceEditor(document:copyMap(jsonDecode(before) as Map),scope:scope,repo:widget.repo,branch:widget.branch)")
canvas_patch('lib/section_preview.dart',"StudioTile(title:'التصميم المتقدم',icon:Icons.palette_outlined","StudioTile(title:'تصميم القسم مباشرة',icon:Icons.palette_outlined")
canvas_patch('lib/studio.dart',"title:'محرر التصميم المتقدم',subtitle:'الأبعاد والخطوط والمظهر والأيقونات والتراجع'","title:scope=='home'?'محرر التصميم المتقدم':'تصميم القسم الأصلي مباشرة',subtitle:'تحرير العنصر الحقيقي والخصائص العامة مع حفظ المسودة'")
# No separate duplicate edit-enabled preview in the section landing page.
# The read-only route is still accessible in view mode.
canvas_patch('lib/section_preview.dart',"if(settings['native']!=false&&(!widget.allowEditing||!['schedule','notifications'].contains(scope)))StudioActionCard","if(settings['native']!=false&&!widget.allowEditing)StudioActionCard")
(root/'test/live_design_contract_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';

void main(){
  testWidgets('live theme changes preserve mounted native field state',(t)async{
    final changes=LiveDesignChanges(false);
    final controller=NativeElementController({},onChanged:(_){});
    final profile=<String,dynamic>{};
    await t.pumpWidget(MaterialApp(home:LiveDesignScope(changes:changes,child:Builder(builder:(c){
      final dark=LiveDesignScope.dark(c)!;
      return Theme(data:AppearanceDesign.theme(ThemeData(brightness:dark?Brightness.dark:Brightness.light),profile,'schedule'),child:NativeElementScope(controller:controller,child:const Scaffold(body:NativeElement(id:'native/schedule/live_field',title:'حقل حقيقي',longPress:false,child:TextField()))));
    }))));
    await t.enterText(find.byType(TextField),'نص أصلي');
    final state=t.state(find.byType(TextField));
    profile['schedule']={'input':{'background':'#356BD3'}};
    changes.refresh();await t.pumpAndSettle();
    expect(t.state(find.byType(TextField)),same(state));
    expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'نص أصلي');
    changes.value=true;await t.pumpAndSettle();
    expect(t.state(find.byType(TextField)),same(state));
    expect(t.takeException(),isNull);
    await t.pumpWidget(const SizedBox.shrink());changes.dispose();controller.dispose();
  });
  test('external draft history restores native element styles without extra writes',(){
    var writes=0;
    final c=NativeElementController({},onChanged:(_)=>writes++);
    c.setStyle('native/records/name',{'background':'#356BD3'});
    expect(writes,1);expect(c.canUndo,true);
    c.syncExternal({});
    expect(c.style('native/records/name'),isEmpty);
    expect(c.canUndo,false);expect(writes,1);
    c.dispose();
  });
}
""",encoding='utf-8')
print('Studio: eight original-screen live design workspaces and unified draft appearance controls integrated.')


# Extend actual element editing, not the standalone example card. The
# clipboard stores visual properties only: copying must not copy navigation.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"import 'dart:convert';","import 'dart:convert';\nimport 'dart:math' as math;")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"  final _undo=<Map<String,dynamic>>[],_redo=<Map<String,dynamic>>[];","""  final _undo=<Map<String,dynamic>>[],_redo=<Map<String,dynamic>>[];
  Map<String,dynamic>? _clipboard;
  bool get canPaste=>_clipboard!=null;
  void copyVisual(Map<String,dynamic> style){_clipboard=_copy(style)..remove('destination');}
  Map<String,dynamic> pasteVisual(Map<String,dynamic> existing)=>{..._copy(_clipboard??{}),if(existing.containsKey('destination'))'destination':existing['destination']};""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"entry.key=='border'||entry.key=='foreground'||entry.key=='background'","['border','foreground','background','gradient','shadow'].contains(entry.key)")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      }else if(entry.key=='destination'){","""      }else if(['blur','offset','angle'].contains(entry.key)){
        final max=entry.key=='blur'?40:entry.key=='offset'?24:360;
        if(value is! num||!value.isFinite||value<0||value>max)throw const FormatException('قيمة تأثير غير صالحة');
      }else if(entry.key=='destination'){""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"    '#176B59':'أخضر','#356BD3':'أزرق','#8056C5':'بنفسجي','#B74772':'وردي','#A66E20':'ذهبي','#168391':'فيروزي','#475569':'رمادي'","""    '#176B59':'أخضر','#356BD3':'أزرق','#8056C5':'بنفسجي','#B74772':'وردي','#A66E20':'ذهبي','#168391':'فيروزي','#475569':'رمادي',
    '#FFFFFF':'أبيض','#111827':'فحمي','#0E7490':'سماوي','#BE123C':'خمري','#EA580C':'برتقالي','#4D7C0F':'زيتوني','#4F46E5':'نيلي','#DB2777':'فوشي'""")
# Exact color entry supplements the expanded palette and keeps validation.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"        Text(label),Wrap(spacing:6,runSpacing:4,children:[","""        Row(children:[Expanded(child:Text(label)),IconButton(tooltip:'لون مخصص',icon:const Icon(Icons.colorize),onPressed:()async{
          var value=(draft[key]??'#176B59').toString();
          final color=await showDialog<String>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,refresh)=>AlertDialog(title:Text(label),content:TextFormField(initialValue:value,maxLength:7,decoration:const InputDecoration(labelText:'HEX #RRGGBB'),onChanged:(v)=>refresh(()=>value=v)),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(value)?()=>Navigator.pop(ctx,value):null,child:const Text('اعتماد'))])));
          if(color!=null&&context.mounted)update(()=>draft[key]=color);
        })]),Wrap(spacing:6,runSpacing:4,children:[""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      return AlertDialog(title:Text(title),content:SingleChildScrollView","""      Widget group(String label,IconData icon,Color accent,List<Widget> children)=>Card(color:Color.alphaBlend(accent.withValues(alpha:.10),Theme.of(context).colorScheme.surface),child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[ListTile(contentPadding:EdgeInsets.zero,leading:CircleAvatar(backgroundColor:accent,child:Icon(icon,color:Colors.white,size:19)),title:Text(label,style:Theme.of(context).textTheme.titleMedium)),...children])));
      return AlertDialog(title:Text(title),content:SingleChildScrollView""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"        const SizedBox(height:10),colorChoice('background','خلفية التحكم'),colorChoice('border','إطار العنصر'),colorChoice('foreground','لون التحكم والأيقونات الموروثة'),\n        number('radius','استدارة الإطار',0,36,18),number('font','حجم النص النسبي',12,24,14),number('padding','المساحة حول العنصر',0,16,0),number('borderWidth','سمك الإطار',0,6,1),","""        const SizedBox(height:10),
        Wrap(spacing:6,runSpacing:6,children:[
          OutlinedButton.icon(onPressed:()=>update(()=>c.copyVisual(draft)),icon:const Icon(Icons.copy),label:const Text('نسخ المظهر')),
          OutlinedButton.icon(onPressed:c.canPaste?()=>update((){final next=c.pasteVisual(draft);draft..clear()..addAll(next);}):null,icon:const Icon(Icons.paste),label:const Text('لصق المظهر')),
        ]),
        group('الألوان',Icons.palette_outlined,const Color(0xff356bd3),[colorChoice('background','خلفية التحكم'),colorChoice('foreground','لون التحكم والأيقونات الموروثة'),colorChoice('border','إطار العنصر'),colorChoice('gradient','نهاية التدرج')]),
        group('الأبعاد والشكل',Icons.aspect_ratio,const Color(0xff168d73),[number('radius','استدارة الإطار',0,36,18),number('font','حجم النص النسبي',12,24,14),number('padding','المساحة حول العنصر',0,16,0),number('borderWidth','سمك الإطار',0,6,1)]),
        group('الظلال والتأثيرات',Icons.layers_outlined,const Color(0xff8056c5),[colorChoice('shadow','لون الظل'),number('blur','انتشار الظل',0,40,8),number('offset','إزاحة الظل',0,24,4),number('angle','زاوية التدرج',0,360,135)]),""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"    final filledColor=background??accent;","""    final gradientEnd=_color(style['gradient']),shadowColor=_color(style['shadow']);
    final angle=((style['angle'] as num?)?.toDouble()??135)*math.pi/180;
    final gradient=gradientEnd==null?null:LinearGradient(begin:Alignment(math.cos(angle),math.sin(angle)),end:Alignment(-math.cos(angle),-math.sin(angle)),colors:[background??base.colorScheme.primary,gradientEnd]);
    final filledColor=background??accent;""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      backgroundColor:filled?enabledValue(filledColor):null,","      backgroundColor:filled?enabledValue(gradient==null?filledColor:Colors.transparent):null,")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      cardTheme:base.cardTheme.copyWith(color:background,shape:shape),","      cardTheme:base.cardTheme.copyWith(color:gradient==null?background:Colors.transparent,shape:shape,shadowColor:shadowColor),")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"    final decorated=Theme(data:theme,child:MediaQuery(data:font==null?media:media.copyWith(textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:child));","""    final decorated=Theme(data:theme,child:MediaQuery(data:font==null?media:media.copyWith(textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:child));
    final backdrop=BoxDecoration(borderRadius:BorderRadius.circular(radius),color:gradient==null&&shadowColor==null?null:background,gradient:gradient,boxShadow:shadowColor==null?null:[BoxShadow(color:shadowColor,blurRadius:(style['blur'] as num?)?.toDouble()??8,offset:Offset(0,(style['offset'] as num?)?.toDouble()??4))]);
""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      GestureDetector(behavior:HitTestBehavior.deferToChild,","      if(gradient!=null||shadowColor!=null)Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:backdrop))),\n      GestureDetector(behavior:HitTestBehavior.deferToChild,")
# Do not weaken the existing native route constraints, and verify that
# visual copying does not move or overwrite any stored behavior.
canvas_patch('test/live_design_contract_test.dart',"  test('external draft history restores native element styles without extra writes',(){","""  test('individual visual clipboard preserves the target action and validates effects',(){
    final c=NativeElementController({},routes:{'records/0':'سجل','lists/1':'قائمة'},onChanged:(_){});
    c.setStyle('native/records/name',{'background':'#356BD3','gradient':'#168D73','shadow':'#111827','angle':135,'blur':8,'destination':'records/0'});
    c.copyVisual(c.style('native/records/name'));
    final pasted=c.pasteVisual({'destination':'lists/1'});
    expect(pasted['destination'],'lists/1');
    expect(pasted['gradient'],'#168D73');
    c.setStyle('native/lists/name',pasted);
    expect(()=>c.setStyle('native/lists/name',{'angle':361}),throwsFormatException);
    expect(c.style('native/lists/name'),pasted);
    c.dispose();
  });
  test('external draft history restores native element styles without extra writes',(){""")
print('Studio: original element controls now offer custom colors, grouped effects, gradient/shadow and visual-only copy/paste.')


# Persistent, deterministic linked numeric fields. Recalculate only on
# explicit local save, in a complete draft transaction. Never transfer
# private/hidden data or modify a relation key, and reject dependency cycles.
canvas_patch('lib/advanced_forms_model.dart',"!['id','name','target','left','right'].contains(k)","!['id','name','target','left','right','calculation'].contains(k)")
canvas_patch('lib/advanced_forms_model.dart',"    PrintTemplate.read(p);","""    for(final relation in maps(relations)){
      final c=relation['calculation'];
      if(c==null)continue;
      if(c is! Map||c.length!=4||!const {'destination','remote','op','constant'}.containsAll(c.keys)||
         !id(c['remote'])||!id(c['destination'])||c['destination']==relation['left']||
         byId[c['destination']]?['type']!='number'||byId[c['destination']]?['hidden']==true||
         !['copy','add','subtract','multiply','divide','percent'].contains(c['op'])||
         c['constant'] is! num||!(c['constant'] as num).isFinite||
         (c['constant'] as num).abs()>1000000000||(c['op']=='divide'&&c['constant']==0))
        throw const FormatException('تعريف حساب مرتبط غير صالح');
    }
    PrintTemplate.read(p);""")
canvas_patch('lib/advanced_forms_model.dart',"    return d;\n  }\n  static String encode","    relationOrder(d);\n    return d;\n  }\n  static String encode")
canvas_patch('lib/advanced_forms_model.dart',"  static String encode(Map d){","""  /// Returns a dependency-first order. Only pages with enabled calculations
  /// create graph edges; ordinary read-only relationships may be reciprocal.
  static List<Map<String,dynamic>> relationOrder(Map d){
    final pages=maps(d['pages']),byPage={for(final p in pages)p['id']:p};
    final protected=<Object?,Set<Object?>>{},written=<Object?,Set<Object?>>{};
    final deps=<Object?,Set<Object?>>{for(final p in pages)p['id']:<Object?>{}};
    for(final p in pages){
      final local=p['id'];
      for(final r in maps(p['relations']??[])){
        final target=r['target'];
        (protected[local]??=<Object?>{}).add(r['left']);
        (protected[target]??=<Object?>{}).add(r['right']);
        final c=r['calculation'];
        if(c==null)continue;
        final remote=byPage[target];
        if(remote==null)throw const FormatException('الجدول المرتبط مفقود');
        final fields=maps(remote['fields']).where((f)=>f['id']==c['remote']).toList();
        if(fields.length!=1||fields.single['type']!='number'||fields.single['hidden']==true)throw const FormatException('قيمة العلاقة يجب أن تكون حقلاً رقمياً ظاهراً');
        if(!(written[local]??=<Object?>{}).add(c['destination']))throw const FormatException('أكثر من حساب مرتبط يكتب الحقل نفسه');
        deps[local]!.add(target);
      }
    }
    for(final entry in written.entries){
      if(entry.value.any((v)=>protected[entry.key]?.contains(v)==true))throw const FormatException('لا يجوز تغيير مفتاح علاقة بحساب تلقائي');
    }
    final order=<Map<String,dynamic>>[],active=<Object?>{},done=<Object?>{};
    void visit(Object? id){
      if(done.contains(id))return;
      if(!active.add(id))throw const FormatException('تبعية حسابية دائرية بين الجداول');
      for(final other in deps[id]??const <Object?>{}){visit(other);}
      active.remove(id);done.add(id);order.add(byPage[id]!);
    }
    for(final p in pages){visit(p['id']);}
    return order;
  }
  static bool hasAutomaticRelations(Map d)=>maps(d['pages']).any((p)=>maps(p['relations']??[]).any((r)=>r['calculation']!=null));
  static Map<String,dynamic> recalculateRelations(Map input){
    final d=decode(jsonEncode(input));
    final pages=maps(d['pages']),byPage={for(final p in pages)p['id']:p};
    for(final p in relationOrder(d)){
      final fs=maps(p['fields']),local={for(final f in fs)f['id']:f};
      final changed=<Map<String,dynamic>>[];
      for(final relation in maps(p['relations']??[])){
        final c=relation['calculation'];
        if(c==null)continue;
        final remote=byPage[relation['target']]!,rfs=maps(remote['fields']),rfields={for(final f in rfs)f['id']:f};
        final left=local[relation['left']]!,right=rfields[relation['right']]!,dest=local[c['destination']]!,source=rfields[c['remote']]!;
        if(left['hidden']==true||right['hidden']==true)throw const FormatException('مفتاح علاقة مخفي');
        final index=<Object,List<Map<String,dynamic>>>{};
        Object? key(Object? v)=>v is num&&v.isFinite?v:v is String&&v.trim().isNotEmpty?v:null;
        for(final row in maps(remote['rows'])){
          final values=row['values'] as Map,k=visible(right,values,rfs)?key(value(right,values,rfs)):null;
          if(k!=null)index.putIfAbsent(k,()=>[]).add(row);
        }
        for(final row in maps(p['rows'])){
          final values=row['values'] as Map,k=visible(left,values,fs)?key(value(left,values,fs)):null;
          final matched=k==null?null:index[k];
          if(matched==null||matched.length!=1)throw FormatException('تعذر الحساب المرتبط: ${p['title']} / ${relation['name']} / ${row['id']}');
          final remoteValues=matched.single['values'] as Map;
          if(!visible(source,remoteValues,rfs)||!visible(dest,values,fs))throw const FormatException('لا يمكن نقل قيمة مخفية');
          final x=value(source,remoteValues,rfs),factor=c['constant'] as num;
          if(x is! num||!x.isFinite)throw const FormatException('القيمة المرتبطة فارغة أو غير رقمية');
          final n=switch(c['op']){'copy'=>x,'add'=>x+factor,'subtract'=>x-factor,'multiply'=>x*factor,'divide'=>x/factor,'percent'=>x*factor/100,_=>throw const FormatException('عملية غير صالحة')};
          if(!n.isFinite)throw const FormatException('نتيجة الحساب المرتبط غير صالحة');
          if(values[dest['id']]!=n){values[dest['id']]=n;changed.add(row);}
        }
      }
      for(final row in changed.toSet()){validateRow(p,row['values'] as Map);}
    }
    decode(jsonEncode(d));
    return d;
  }
  static String encode(Map d){""")
# A save with derived fields is a single atomic transaction. Keep the
# original stored draft if any relationship/validation fails.
canvas_patch('lib/advanced_forms_page.dart',"final raw=await compute(AdvancedForms.encode,next);if(backup)await LocalBackupHistory.create(prefs);","final automatic=AdvancedForms.hasAutomaticRelations(next);if(automatic)next=await compute(AdvancedForms.recalculateRelations,next);final raw=await compute(AdvancedForms.encode,next);if(backup||automatic)await LocalBackupHistory.create(prefs);")
# Relationship configuration is placed in the existing relationship editor
# rather than creating another entry. Preview against the complete document
# (including chained dependencies), then approve a single validated save.
canvas_patch('lib/batch_records.dart',"  void previewCopy(){","""  Future<void> configureCalculation(Map profile)async{
    final remotePage=widget.targets.firstWhere((p)=>p['id']==profile['target']);
    final local=BatchRecords.fields(draft)..removeWhere((k,f)=>k==profile['left']||f['type']!='number'||f['hidden']==true);
    final remoteFields=BatchRecords.fields(remotePage)..removeWhere((_,f)=>f['type']!='number'||f['hidden']==true);
    if(local.isEmpty||remoteFields.isEmpty){setState(()=>error='أضف حقلاً رقمياً ظاهراً في الجدولين أولاً');return;}
    final existing=profile['calculation'] as Map?;
    var active=existing!=null;
    var dest=existing?['destination'] as String? ??local.keys.first;
    var source=existing?['remote'] as String? ??remoteFields.keys.first;
    var op=existing?['op'] as String? ??'copy';
    var operand=(existing?['constant']??1).toString();
    if(!local.containsKey(dest))dest=local.keys.first;
    if(!remoteFields.containsKey(source))source=remoteFields.keys.first;
    final result=await showDialog<Map<String,dynamic>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,refresh){
      Widget picker(String label,String value,Map<String,Map> options,ValueChanged<String?> f)=>DropdownButtonFormField<String>(initialValue:value,isExpanded:true,decoration:InputDecoration(labelText:label),items:[for(final e in options.entries)DropdownMenuItem(value:e.key,child:Text(e.value['label'].toString()))],onChanged:f);
      final number=num.tryParse(operand);
      final valid=number!=null&&number.isFinite&&number.abs()<=1000000000&&(op!='divide'||number!=0);
      return AlertDialog(title:const Text('الحساب التلقائي المرتبط'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        const Text('عند حفظ مساحة العمل يُعاد احتساب الحقل من السجل المرتبط. أي قيمة ناقصة أو مفتاح مكرر أو تبعية دائرية يوقف الحفظ بالكامل.'),
        SwitchListTile(title:const Text('تفعيل الحساب عند الحفظ'),value:active,onChanged:(v)=>refresh(()=>active=v)),
        if(active)...[
          picker('الحقل المحلي الناتج',dest,local,(v){if(v!=null)refresh(()=>dest=v);}),
          picker('المصدر الرقمي المرتبط',source,remoteFields,(v){if(v!=null)refresh(()=>source=v);}),
          DropdownButtonFormField<String>(initialValue:op,decoration:const InputDecoration(labelText:'المعادلة'),items:[for(final e in const {'copy':'نقل القيمة','add':'القيمة + ثابت','subtract':'القيمة − ثابت','multiply':'القيمة × ثابت','divide':'القيمة ÷ ثابت','percent':'نسبة مئوية من القيمة'}.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v){if(v!=null)refresh(()=>op=v);}),
          if(op!='copy')TextFormField(initialValue:operand,keyboardType:const TextInputType.numberWithOptions(decimal:true,signed:true),decoration:const InputDecoration(labelText:'الثابت أو النسبة'),onChanged:(v)=>refresh(()=>operand=v)),
        ],
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:!active||op=='copy'||valid?()=>Navigator.pop(ctx,<String,dynamic>{if(active)...{'destination':dest,'remote':source,'op':op,'constant':op=='copy'?1:number!}}):null,child:const Text('اختبار القاعدة'))]);
    }));
    if(result==null||!mounted)return;
    try{
      final candidate=AdvancedForms.copy(draft),definitions=AdvancedForms.maps(candidate['relations']);
      final selected=definitions.firstWhere((r)=>r['id']==profile['id']);
      if(result.isEmpty){selected.remove('calculation');}else{selected['calculation']=result;}
      final checked=AdvancedForms.recalculateRelations({'schema':1,'pages':[candidate,...widget.targets]});
      final page=AdvancedForms.maps(checked['pages']).firstWhere((p)=>p['id']==candidate['id']);
      setState((){draft..clear()..addAll(page);changed=true;copyPreview=null;resultRowsReset();error='تم اختبار القاعدة؛ احفظ التعريف لاعتمادها.';});
    }catch(e){setState(()=>error=e.toString());}
  }
  void resultRowsReset(){result=null;destination=null;remote=null;}
  void previewCopy(){""")
canvas_patch('lib/batch_records.dart',"for(final profile in profiles)Card(child:ListTile(title:Text(profile['name'].toString()),onTap:()=>selectProfile(profile),trailing:IconButton(icon:const Icon(Icons.delete_outline),onPressed:()=>setState((){profiles.remove(profile);changed=true;copyPreview=null;})))),","""for(final profile in profiles)Card(child:ListTile(title:Text(profile['name'].toString()),subtitle:Text(profile['calculation']==null?'علاقة استعلام':'حساب تلقائي عند الحفظ'),onTap:()=>selectProfile(profile),trailing:Row(mainAxisSize:MainAxisSize.min,children:[
          IconButton(tooltip:'الحساب التلقائي',icon:const Icon(Icons.calculate_outlined),onPressed:()=>configureCalculation(profile)),
          IconButton(tooltip:'حذف تعريف العلاقة',icon:const Icon(Icons.delete_outline),onPressed:()=>setState((){profiles.remove(profile);changed=true;copyPreview=null;})),
        ]))),""")
(root/'test/linked_calculations_test.dart').write_text("""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import '../lib/advanced_forms_model.dart';

Map<String,dynamic> page(String id,num value)=>{...AdvancedForms.page(id),'id':id,
 'fields':<Map<String,dynamic>>[
 {'id':'student_key','label':'معرف','type':'text','required':true,'hidden':false},
 {'id':'raw_grade','label':'قيمة','type':'number','required':true,'hidden':false},
 {'id':'derived_grade','label':'محسوب','type':'number','required':false,'hidden':false}],
 'rows':<Map<String,dynamic>>[{'id':'row_one','values':{'student_key':'أ','raw_grade':value}}]};
Map<String,dynamic> relation(String id,String target,{String remote='raw_grade',String op='percent',num constant=50})=>{'id':id,'name':'حساب','target':target,'left':'student_key','right':'student_key',
 'calculation':{'destination':'derived_grade','remote':remote,'op':op,'constant':constant}};
void main(){
 test('linked numeric values recalculate in dependency order, persist and do not mutate source',(){
   final a=page('page_one',80),b=page('page_two',60),c=page('page_three',100);
   a['relations']=[relation('rel_one','page_two',remote:'derived_grade',op:'add',constant:5)];
   b['relations']=[relation('rel_two','page_three')];
   final input={'schema':1,'pages':[a,b,c]};
   final out=AdvancedForms.recalculateRelations(input);
   expect(out['pages'][0]['rows'][0]['values']['derived_grade'],55);
   expect(out['pages'][1]['rows'][0]['values']['derived_grade'],50);
   expect(a['rows'][0]['values'].containsKey('derived_grade'),false);
   expect(AdvancedForms.decode(AdvancedForms.encode(out)),out);
   out['pages'][2]['rows'][0]['values']['raw_grade']=80;
   final changed=AdvancedForms.recalculateRelations(out);
   expect(changed['pages'][0]['rows'][0]['values']['derived_grade'],45);
   expect(out['pages'][0]['rows'][0]['values']['derived_grade'],55);
 });
 test('reject ambiguity, hidden values, cycles and key overwrites atomically',(){
   final a=page('page_one',80),b=page('page_two',100);
   a['relations']=[relation('rel_one','page_two')];
   final d={'schema':1,'pages':[a,b]},before=jsonEncode(a);
   (b['rows'] as List).add({'id':'row_two','values':{'student_key':'أ','raw_grade':75}});
   expect(()=>AdvancedForms.recalculateRelations(d),throwsFormatException);
   expect(jsonEncode(a),before);
   (b['rows'] as List).removeLast();
   b['fields'][1]['hidden']=true;
   expect(()=>AdvancedForms.recalculateRelations(d),throwsFormatException);
   b['fields'][1]['hidden']=false;
   b['relations']=[relation('rel_two','page_one')];
   expect(()=>AdvancedForms.recalculateRelations(d),throwsFormatException);
   b.remove('relations');
   a['relations'][0]['calculation']['destination']='student_key';
   expect(()=>AdvancedForms.recalculateRelations(d),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: automatic cross-table calculations integrated into real local save, with dependency ordering and atomic validation.')


# Replace the old synthetic-preview route regression with a stronger test:
# open the actual library screen, edit a genuine control, adjust general
# properties, and verify the original section remains mounted.
canvas_patch('lib/native_preview/native_section.dart',"  final raw=await SharedPreferencesAsync().getString('plan_draft_${repo}_$branch');","  final raw=repo.isEmpty?null:await SharedPreferencesAsync().getString('plan_draft_${repo}_$branch');")
canvas_patch('lib/native_preview/native_section.dart',"final raw=await SharedPreferencesAsync().getString('catalog_draft_${name}_$branch')??await rootBundle.loadString","final raw=(repo.isEmpty?null:await SharedPreferencesAsync().getString('catalog_draft_${name}_$branch'))??await rootBundle.loadString")
canvas_patch('test/manager_material_routes_test.dart',"import 'package:flutter/material.dart';","import 'package:flutter/material.dart';\nimport 'package:madrasati_cards/native_element.dart';\nimport 'package:flutter/services.dart';\nimport '../lib/appearance_editor.dart';\nimport '../lib/native_preview/native_section.dart';")
p=root/'test/manager_material_routes_test.dart'
s=p.read_text(encoding='utf-8')
start=s.index("      await tester.tap(find.text('التصميم المتقدم'));")
end=s.index("      expect(tester.takeException(),isNull);",start)
s=s[:start]+"""      await tester.runAsync(()async{
        await rootBundle.loadString('packages/iraqi_school_library_dual/assets/library_seed.json');
        await tester.tap(find.text('تصميم القسم مباشرة'));await tester.pump();
        final deadline=DateTime.now().add(const Duration(seconds:15));
        while(DateTime.now().isBefore(deadline)){
          await Future<void>.delayed(const Duration(milliseconds:50));await tester.pump();
          if(find.byType(NativeElement).evaluate().isNotEmpty||find.textContaining('تعذر فتح المعاينة:').evaluate().isNotEmpty)break;
        }
      });
      await tester.pumpAndSettle();
      expect(find.byType(AppearanceEditor),findsOneWidget);
      expect(find.byType(NativeSectionPreview),findsOneWidget);
      expect(find.textContaining('تعذر فتح المعاينة:'),findsNothing);
      expect(find.text('بطاقة المعاينة'),findsNothing);
      expect(find.text('تجربة زر وحوار'),findsNothing);
      expect(find.byType(NativeElement),findsWidgets);
      final sectionState=tester.state(find.byType(NativeSectionPreview));
      final controller=tester.widget<NativeElementScope>(find.byType(NativeElementScope).first).notifier!;
      await tester.tap(find.byTooltip('تحرير العناصر الأصلية').first);await tester.pumpAndSettle();
      final controls=find.byWidgetPredicate((w)=>w is GestureDetector&&w.key is ValueKey<String>&&(w.key as ValueKey<String>).value.startsWith('native-edit-')).hitTestable();
      expect(controls,findsWidgets);
      final control=controls.first;
      final id=(tester.widget<GestureDetector>(control).key as ValueKey<String>).value.substring('native-edit-'.length);
      await tester.tap(control);await tester.pumpAndSettle();
      expect(find.text('تطبيق خصائص العنصر'),findsOneWidget);
      final color=find.byKey(const ValueKey('native-color-background-#356BD3'));
      await Scrollable.ensureVisible(tester.element(color),alignment:.5);await tester.pumpAndSettle();
      await tester.tap(color.hitTestable());await tester.pumpAndSettle();
      await tester.tap(find.text('تطبيق خصائص العنصر'));await tester.pumpAndSettle();
      expect(controller.style(id)['background'],'#356BD3');
      await tester.tap(find.text('الخصائص'));await tester.pumpAndSettle();
      expect(find.text('خصائص التصميم'),findsOneWidget);
      await tester.tap(find.text('حقول الإدخال').hitTestable().first);await tester.pumpAndSettle();
      expect(tester.state(find.byType(NativeSectionPreview)),same(sectionState));
      await tester.tap(find.byTooltip('تبديل إضاءة المعاينة').first);await tester.pumpAndSettle();
      expect(tester.state(find.byType(NativeSectionPreview)),same(sectionState));
      await tester.tap(find.byTooltip('طي لوحة الخصائص'));await tester.pumpAndSettle();
      expect(controller.style(id)['background'],'#356BD3');
      await tester.tap(find.text('حفظ تصميم القسم في المسودة'));await tester.pumpAndSettle();
      expect(find.byType(AppearanceEditor),findsNothing);
"""+s[end:]
p.write_text(s,encoding='utf-8')
print('Studio: production route regression now exercises the real source control, live property panel and save transaction.')


# Structural regressions: editable table cells, Office Math and DrawingML,
# no overlapping or ragged free tables accepted. PDF is generated as well.
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'", """ test('free tables and stacked fractions reach real exports',()async{
 final p=mediaPage(),t=p['printTemplate'] as Map;
 t['canvasHeight']=120;
 t['canvas']=[
   {'kind':'table','x':0,'y':0,'w':60,'h':100,'cells':[['A','B'],['C','D']]},
   {'kind':'fraction','x':60,'y':0,'w':40,'h':60,'numerator':'3','denominator':'4'},
 ];
 final word=ZipDecoder().decodeBytes(AdvancedFormsExport.word(p));
 final xlsx=ZipDecoder().decodeBytes(AdvancedFormsExport.excel(p));
 final w=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
 expect(w.descendants.whereType<XmlElement>().where((e)=>e.name.local=='tbl').length,2);
 expect(w.descendants.whereType<XmlElement>().where((e)=>e.name.local=='f').length,1);
 final x=XmlDocument.parse(utf8.decode(xlsx.files.firstWhere((f)=>f.name=='xl/drawings/drawing1.xml').content as List<int>));
 expect(x.descendants.whereType<XmlElement>().where((e)=>e.name.local=='sp').length,7);
 expect(x.innerText,contains('A'));expect(x.innerText,contains('D'));
 final pdf=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(pdf.take(4).toList()),'%PDF');
 (t['canvas'] as List).first['cells']=[['A'],['B','C']];
 expect(()=>AdvancedFormsExport.word(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
print('Studio: free tables and structured fractions integrated with native PDF, Word and Excel exporters.')


# Native, bounded action sequences. Dialog steps can precede exactly one
# terminal action. No arbitrary code, multiple route pushes, or disabled
# control bypass. The same validator is used for the stored draft and editor.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"class NativeElementController extends ChangeNotifier {","""class NativeActionSequence{
  static List<Map<String,dynamic>> read(Object? raw,Map<String,String> routes){
    if(raw is! List||raw.isEmpty||raw.length>6)throw const FormatException('تسلسل الإجراءات غير صالح');
    final result=<Map<String,dynamic>>[];
    for(var i=0;i<raw.length;i++){
      final step=raw[i];
      if(step is! Map)throw const FormatException('إجراء غير صالح');
      final type=step['type'],last=i==raw.length-1;
      if(type=='confirm'||type=='message'){
        if(last||step.length!=2||step['text'] is! String||(step['text'] as String).trim().isEmpty||(step['text'] as String).length>240)throw const FormatException('رسالة أو تأكيد غير صالح');
      }else if(type=='original'){
        if(!last||step.length!=1)throw const FormatException('يجب أن تكون الوظيفة الأصلية آخر إجراء');
      }else if(type=='route'){
        if(!last||step.length!=2||step['target'] is! String||!routes.containsKey(step['target']))throw const FormatException('وجهة غير متاحة أو إجراء بعد الانتقال');
      }else{throw const FormatException('إجراء غير مدعوم');}
      result.add(Map<String,dynamic>.from(step));
    }
    return result;
  }
  static Future<bool> run(List<Map<String,dynamic>> steps,{required Future<bool> Function(String) confirm,required Future<void> Function(String) message,required VoidCallback? original,required ValueChanged<String>? navigate,required bool Function() active})async{
    for(final step in steps){
      if(!active())return false;
      switch(step['type']){
        case 'confirm':if(!await confirm(step['text'] as String))return false;break;
        case 'message':await message(step['text'] as String);break;
        case 'original':if(original==null)return false;original();return true;
        case 'route':if(navigate==null)return false;navigate(step['target'] as String);return true;
        default:return false;
      }
    }
    return false;
  }
}

class NativeElementController extends ChangeNotifier {""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"void copyVisual(Map<String,dynamic> style){_clipboard=_copy(style)..remove('destination');}","void copyVisual(Map<String,dynamic> style){_clipboard=_copy(style)..remove('destination')..remove('actions');}")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"if(existing.containsKey('destination'))'destination':existing['destination']};","if(existing.containsKey('destination'))'destination':existing['destination'],if(existing.containsKey('actions'))'actions':existing['actions']};")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      }else if(entry.key=='destination'){","""      }else if(entry.key=='actions'){
        if(style.containsKey('destination'))throw const FormatException('اختر تسلسلاً أو وجهة مباشرة، وليس الاثنين');
        NativeActionSequence.read(value,routes);
      }else if(entry.key=='destination'){""")
canvas_patch('lib/appearance_design.dart',"import 'native_actions.dart';","import 'native_actions.dart';\nimport 'package:madrasati_cards/native_element.dart';")
canvas_patch('lib/appearance_design.dart',"if(e.key.toString().startsWith('native/')&&value is Map&&value.containsKey('destination')){if(!NativeActions.targets.containsKey(value['destination']))throw const FormatException('وجهة عنصر غير مسجلة');final visual=clone(value)..remove('destination');read({'home':{'card':visual}});}","""if(e.key.toString().startsWith('native/')&&value is Map&&(value.containsKey('destination')||value.containsKey('actions'))){
      if(value.containsKey('destination')&&(!NativeActions.targets.containsKey(value['destination'])||value.containsKey('actions')))throw const FormatException('وجهة عنصر غير مسجلة أو متعارضة');
      if(value.containsKey('actions'))NativeActionSequence.read(value['actions'],NativeActions.targets);
      final visual=clone(value)..remove('destination')..remove('actions');read({'home':{'card':visual}});
    }""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"  bool get actionEnabled=>","""  VoidCallback? get originalAction{
    final w=child;
    if(w is ButtonStyleButton)return w.onPressed;
    if(w is IconButton)return w.onPressed;
    if(w is ListTile)return w.enabled?w.onTap:null;
    if(w is FloatingActionButton)return w.onPressed;
    return null;
  }
  Future<void> executeSequence(BuildContext context,NativeElementController c,List<Map<String,dynamic>> steps)async{
    if(!actionEnabled||c.editing)return;
    bool active()=>context.mounted&&!c.editing&&actionEnabled;
    try{
      await NativeActionSequence.run(steps,
        active:active,original:originalAction,navigate:c.onNavigate,
        confirm:(text)async=>(await showDialog<bool>(context:context,builder:(d)=>AlertDialog(title:const Text('تأكيد الإجراء'),content:Text(text),actions:[TextButton(onPressed:()=>Navigator.pop(d,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(d,true),child:const Text('متابعة'))])))==true,
        message:(text)async{await showDialog<void>(context:context,builder:(d)=>AlertDialog(title:const Text('رسالة الإجراء'),content:Text(text),actions:[FilledButton(onPressed:()=>Navigator.pop(d),child:const Text('متابعة'))]));});
    }catch(e){if(context.mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(e.toString())));}
  }
  bool get actionEnabled=>""")
# Editor supports the original control when its callback is directly
# accessible. Catalog-only entries may create route-ending sequences.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"  Future<void> edit(BuildContext context,NativeElementController c)async{","""  Future<List<Map<String,dynamic>>?> editSequence(BuildContext context,NativeElementController c,Map draft)async{
    final steps=draft['actions'] is List?NativeActionSequence.read(draft['actions'],c.routes):<Map<String,dynamic>>[
      if(draft['destination'] is String&&c.routes.containsKey(draft['destination'])){'type':'route','target':draft['destination']}
      else if(originalAction!=null){'type':'original'}
      else if(c.routes.isNotEmpty){'type':'route','target':c.routes.keys.first}
    ];
    if(steps.isEmpty)return null;
    return showDialog<List<Map<String,dynamic>>>(context:context,builder:(d)=>StatefulBuilder(builder:(d,refresh){
      final terminal=steps.last;
      final options=<String,String>{if(originalAction!=null||terminal['type']=='original')'original':'تنفيذ الوظيفة الأصلية',for(final r in c.routes.entries)r.key:r.value};
      final selected=terminal['type']=='original'?'original':terminal['target'] as String;
      return AlertDialog(title:const Text('تسلسل إجراءات العنصر'),content:SizedBox(width:420,child:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        const Text('الخطوات بالترتيب، ثم وظيفة نهائية واحدة. إلغاء التأكيد يوقف التنفيذ. لا يعمل التسلسل إذا كان العنصر معطلاً.'),
        for(var i=0;i<steps.length-1;i++)Card(child:Padding(padding:const EdgeInsets.all(8),child:Column(children:[
          Row(children:[Expanded(child:Text((i+1).toString()+' • '+(steps[i]['type']=='confirm'?'تأكيد':'رسالة'))),IconButton(onPressed:i==0?null:()=>refresh((){final step=steps.removeAt(i);steps.insert(i-1,step);}),icon:const Icon(Icons.arrow_upward)),IconButton(onPressed:()=>refresh(()=>steps.removeAt(i)),icon:const Icon(Icons.delete_outline))]),
          TextFormField(key:ObjectKey(steps[i]),initialValue:steps[i]['text'] as String,maxLength:240,decoration:const InputDecoration(labelText:'النص'),onChanged:(v)=>refresh(()=>steps[i]['text']=v)),
        ]))),
        Wrap(spacing:6,children:[
          OutlinedButton.icon(onPressed:steps.length>=6?null:()=>refresh(()=>steps.insert(steps.length-1,{'type':'confirm','text':'هل تريد المتابعة؟'})),icon:const Icon(Icons.verified_outlined),label:const Text('إضافة تأكيد')),
          OutlinedButton.icon(onPressed:steps.length>=6?null:()=>refresh(()=>steps.insert(steps.length-1,{'type':'message','text':'رسالة توضيحية'})),icon:const Icon(Icons.message_outlined),label:const Text('إضافة رسالة')),
        ]),
        DropdownButtonFormField<String>(initialValue:options.containsKey(selected)?selected:options.keys.first,isExpanded:true,decoration:const InputDecoration(labelText:'الإجراء النهائي'),items:[for(final e in options.entries)DropdownMenuItem(value:e.key,child:Text(e.value,overflow:TextOverflow.ellipsis))],onChanged:(v){if(v!=null)refresh(()=>steps[steps.length-1]=v=='original'?{'type':'original'}:{'type':'route','target':v});}),
      ]))),actions:[TextButton(onPressed:()=>Navigator.pop(d),child:const Text('إلغاء')),TextButton(onPressed:()=>Navigator.pop(d,<Map<String,dynamic>>[]),child:const Text('إزالة التسلسل')),FilledButton(onPressed:steps.take(steps.length-1).every((s)=>(s['text'] as String).trim().isNotEmpty)?()=>Navigator.pop(d,NativeActionSequence.read(steps,c.routes)):null,child:const Text('اعتماد التسلسل'))]);
    }));
  }
  Future<void> edit(BuildContext context,NativeElementController c)async{""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"if(canRedirect&&c.routes.isNotEmpty)DropdownButtonFormField<String>","if(canRedirect&&c.routes.isNotEmpty&&!draft.containsKey('actions'))DropdownButtonFormField<String>")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"        const SizedBox(height:10),\n        Wrap(spacing:6,runSpacing:6,children:[","""        if(canRedirect&&(originalAction!=null||c.routes.isNotEmpty))OutlinedButton.icon(onPressed:()async{
          final next=await editSequence(context,c,draft);
          if(next!=null&&context.mounted)update((){if(next.isEmpty){draft.remove('actions');}else{draft.remove('destination');draft['actions']=next;}});
        },icon:const Icon(Icons.account_tree_outlined),label:Text(draft.containsKey('actions')?'تحرير تسلسل الإجراءات':'إنشاء تسلسل إجراءات')),
        const SizedBox(height:10),
        Wrap(spacing:6,runSpacing:6,children:[""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"    final redirect=canRedirect&&actionEnabled&&destination is String&&c.routes.containsKey(destination)&&c.onNavigate!=null;","""    List<Map<String,dynamic>>? steps;
    if(canRedirect&&actionEnabled&&style['actions']!=null){
      try{
        final candidate=NativeActionSequence.read(style['actions'],c.routes);
        if(candidate.last['type']=='original'?originalAction!=null:c.onNavigate!=null)steps=candidate;
      }on FormatException{/* A previously disabled destination falls back to original. */}
    }
    final redirect=canRedirect&&actionEnabled&&destination is String&&c.routes.containsKey(destination)&&c.onNavigate!=null;
    final intercept=redirect||steps!=null;""")
# The original expression occurs three times on one line, use exact count
# replacement for the other two occurrences.
p=root/'preview_modules/card_settings/lib/native_element.dart'
s=p.read_text(encoding='utf-8')
s=s.replace('c.editing||redirect','c.editing||intercept')
p.write_text(s,encoding='utf-8')
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      else if(redirect)Positioned.fill","      else if(steps!=null)Positioned.fill(child:Semantics(button:true,label:title,child:GestureDetector(behavior:HitTestBehavior.opaque,onTap:()=>executeSequence(context,c,steps!),onLongPress:c.editable?()=>edit(context,c):null)))\n      else if(redirect)Positioned.fill")
(root/'test/native_action_sequence_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';

void main(){
  test('ordered action sequence stops on rejected confirmation and calls original once',()async{
    final actions=NativeActionSequence.read([{'type':'message','text':'أولاً'},{'type':'confirm','text':'متابعة؟'},{'type':'original'}],{});
    final observed=<String>[];
    expect(await NativeActionSequence.run(actions,active:()=>true,message:(v)async{observed.add(v);},confirm:(v)async{observed.add(v);return false;},original:()=>observed.add('original'),navigate:null),false);
    expect(observed,['أولاً','متابعة؟']);
    observed.clear();
    expect(await NativeActionSequence.run(actions,active:()=>true,message:(v)async{observed.add(v);},confirm:(v)async{observed.add(v);return true;},original:()=>observed.add('original'),navigate:null),true);
    expect(observed,['أولاً','متابعة؟','original']);
  });
  test('unregistered routes, intermediate execution and invalid messages fail validation',(){
    expect(()=>NativeActionSequence.read([{'type':'route','target':'unknown'}],{}),throwsFormatException);
    expect(()=>NativeActionSequence.read([{'type':'original'},{'type':'original'}],{}),throwsFormatException);
    expect(()=>NativeActionSequence.read([{'type':'message','text':''},{'type':'original'}],{}),throwsFormatException);
    final style={'actions':[{'type':'confirm','text':'متابعة؟'},{'type':'original'}],'background':'#356BD3'};
    expect(AppearanceDesign.readElements({'native/records/button':style})['native/records/button'],style);
    final c=NativeElementController({},onChanged:(_){});
    c.setStyle('native/records/button',style);
    c.copyVisual(style);
    expect(c.pasteVisual({}).containsKey('actions'),false);
    c.dispose();
  });
}
""",encoding='utf-8')
print('Studio: ordered confirm/message/native-action sequences connected to original controls and local draft validation.')


# User-defined question types composed from original, printable editor
# elements. Each inserted question receives fresh IDs; existing exams never
# change when a preset is edited. No second question editor or fake action.
(root/'lib/question_type_policy.dart').write_text("""import 'dart:convert';

class QuestionTypePolicy{
  static const kinds=['نص حر','خيارات متعددة','صح أو خطأ','مطابقة','تعريف','مثال محلول'];
  static List<Map<String,dynamic>> read(Object? raw){
    if(raw==null)return [];
    if(raw is! List||raw.length>30)throw const FormatException('أنواع الأسئلة غير صالحة');
    final rows=(jsonDecode(jsonEncode(raw)) as List).cast<Map<String,dynamic>>();
    final ids=<String>{},names=<String>{};
    for(final r in rows){
      if(!const {'id','name','kind','prompt','mark','branches','branchMark','required','lines','layout','language','options','second','correct','answer','term','solution'}.containsAll(r.keys)||r.length!=17)throw const FormatException('خصائص نوع سؤال غير معروفة');
      for(final e in const {'id':80,'name':80,'prompt':1000,'options':1500,'second':1500,'correct':80,'answer':1000,'term':120,'solution':1500}.entries){
        final v=r[e.key];if(v is! String||v.length>e.value)throw const FormatException('نص نوع سؤال غير صالح');
      }
      if(!RegExp(r'^preset_[a-z0-9_]{1,70}$').hasMatch(r['id'] as String)||!ids.add(r['id'] as String)||!(r['name'] as String).trim().isNotEmpty||!names.add((r['name'] as String).trim()))throw const FormatException('اسم أو معرف نوع سؤال مكرر');
      for(final e in const {'mark':1000,'branches':8,'branchMark':1000,'required':8,'lines':12}.entries){
        final v=r[e.key];if(v is! int||v<0||v>e.value)throw const FormatException('عدد أو درجة خارج الحدود');
      }
      if((r['required'] as int)>(r['branches'] as int)||!kinds.contains(r['kind'])||!['كل نقطة بسطر','متسلسلة داخل السطر'].contains(r['layout'])||!['عربي','English'].contains(r['language']))throw const FormatException('هيكل نوع السؤال غير صالح');
      final opts=(r['options'] as String).split('\\n').where((s)=>s.trim().isNotEmpty).toList();
      final second=(r['second'] as String).split('\\n').where((s)=>s.trim().isNotEmpty).toList();
      if(r['kind']=='خيارات متعددة'&&(opts.length<2||opts.length>12||r['correct']!=''&&!(int.tryParse(r['correct'] as String)!=null&&int.parse(r['correct'] as String)>=1&&int.parse(r['correct'] as String)<=opts.length)))throw const FormatException('حدد من خيارين إلى ١٢ ورقم الإجابة الصحيح');
      if(r['kind']=='مطابقة'&&(opts.length<2||opts.length>12||opts.length!=second.length))throw const FormatException('عمودا المطابقة يجب أن يتساويا في العدد');
      if(r['kind']=='صح أو خطأ'&&!['','صح','خطأ'].contains(r['correct']))throw const FormatException('إجابة صح أو خطأ غير صالحة');
    }
    return rows;
  }
  static Map<String,dynamic> blank(String id)=>{'id':id,'name':'','kind':'نص حر','prompt':'','mark':10,'branches':0,'branchMark':5,'required':0,'lines':0,'layout':'كل نقطة بسطر','language':'عربي','options':'','second':'','correct':'','answer':'','term':'','solution':''};
}
""",encoding='utf-8')
(root/'lib/question_type_editor.dart').write_text("""import 'package:flutter/material.dart';
import 'question_type_policy.dart';

class QuestionTypeEditor extends StatefulWidget{
  const QuestionTypeEditor({super.key,required this.initial});
  final Object? initial;
  @override State<QuestionTypeEditor> createState()=>_QuestionTypeEditorState();
}
class _QuestionTypeEditorState extends State<QuestionTypeEditor>{
  late List<Map<String,dynamic>> rows=QuestionTypePolicy.read(widget.initial);
  String error='';
  String nextId(){for(var i=1;;i++){final id='preset_$i';if(!rows.any((r)=>r['id']==id))return id;}}
  Future<void> edit([Map<String,dynamic>? previous])async{
    final draft=Map<String,dynamic>.of(previous??QuestionTypePolicy.blank(nextId()));
    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>QuestionTypeDetail(initial:draft)));
    if(result==null||!mounted)return;
    try{
      final next=[for(final r in rows)if(r['id']!=result['id'])r,result];
      final checked=QuestionTypePolicy.read(next);
      setState((){rows=checked;error='';});
    }catch(e){setState(()=>error=e.toString());}
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('أنواع الأسئلة المخصصة')),body:ListView(padding:const EdgeInsets.all(12),children:[
    const Text('أنشئ نوعاً مبنياً من عناصر أسئلتي الأصلية. يظهر النوع في زر إضافة سؤال، وتستطيع تعديل كل عنصر بعد الإدراج. لا تتغير أوراقك السابقة.'),
    if(rows.isEmpty)const Padding(padding:EdgeInsets.all(16),child:Text('لا توجد أنواع مخصصة؛ يمكنك إنشاء أول نوع.')),
    for(final r in rows)Card(child:ListTile(leading:CircleAvatar(backgroundColor:const Color(0xff8056c5),child:const Icon(Icons.quiz_outlined,color:Colors.white)),title:Text(r['name'] as String),subtitle:Text(r['kind'].toString()+' • '+r['branches'].toString()+' فروع'),onTap:()=>edit(r),trailing:IconButton(tooltip:'حذف تعريف النوع',icon:const Icon(Icons.delete_outline),onPressed:()async{final yes=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('حذف تعريف النوع فقط؟'),content:const Text('لن تتغير الأسئلة التي أُنشئت سابقاً.'),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('حذف'))]));if(yes==true&&mounted)setState(()=>rows.remove(r));}))),
    FilledButton.tonalIcon(onPressed:rows.length<30?()=>edit():null,icon:const Icon(Icons.add),label:const Text('إنشاء نوع سؤال')),
    if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
  ]),bottomNavigationBar:SafeArea(child:Padding(padding:const EdgeInsets.all(12),child:FilledButton.icon(onPressed:()=>Navigator.pop(context,QuestionTypePolicy.read(rows)),icon:const Icon(Icons.save),label:const Text('حفظ الأنواع في المسودة')))));
}
class QuestionTypeDetail extends StatefulWidget{
  const QuestionTypeDetail({super.key,required this.initial});
  final Map<String,dynamic> initial;
  @override State<QuestionTypeDetail> createState()=>_QuestionTypeDetailState();
}
class _QuestionTypeDetailState extends State<QuestionTypeDetail>{
  late final data=Map<String,dynamic>.of(widget.initial);
  String error='';
  Widget text(String k,String label,int limit,{int lines=1})=>TextFormField(key:ValueKey(k),initialValue:data[k] as String,maxLength:limit,maxLines:lines,decoration:InputDecoration(labelText:label),onChanged:(v)=>data[k]=v);
  Widget pick(String k,String label,List<String> values)=>DropdownButtonFormField<String>(key:ValueKey(k),initialValue:data[k] as String,decoration:InputDecoration(labelText:label),isExpanded:true,items:[for(final v in values)DropdownMenuItem(value:v,child:Text(v.isEmpty?'بلا تحديد':v))],onChanged:(v){if(v!=null)setState(()=>data[k]=v);});
  Widget number(String k,String label,int max)=>DropdownButtonFormField<int>(key:ValueKey(k+'-'+max.toString()),initialValue:data[k] as int,decoration:InputDecoration(labelText:label),items:[for(var i=0;i<=max;i++)DropdownMenuItem(value:i,child:Text(i.toString()))],onChanged:(v){if(v!=null)setState((){data[k]=v;if(k=='branches'&&(data['required'] as int)>v)data['required']=0;});});
  Widget mark(String k,String label)=>TextFormField(initialValue:data[k].toString(),keyboardType:TextInputType.number,decoration:InputDecoration(labelText:label),onChanged:(v)=>data[k]=int.tryParse(v)??-1);
  void save(){try{Navigator.pop(context,QuestionTypePolicy.read([data]).single);}catch(e){setState(()=>error=e.toString());}}
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('بناء نوع سؤال')),body:ListView(padding:const EdgeInsets.all(14),children:[
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[text('name','اسم النوع',80),pick('kind','المكوّن الأصلي',QuestionTypePolicy.kinds),text('prompt','تعليمات أو نص افتراضي',1000,lines:3),pick('language','اللغة',['عربي','English'])]))),
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[
      mark('mark','درجة السؤال'),number('branches','عدد الفروع',8),
      if((data['branches'] as int)>0)...[mark('branchMark','درجة كل فرع'),number('required','عدد الفروع المطلوبة (صفر = الكل)',data['branches'] as int),pick('layout','ترتيب الفروع',['كل نقطة بسطر','متسلسلة داخل السطر'])],
      number('lines','أسطر الإجابة',12),
    ]))),
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[
      if(['خيارات متعددة','مطابقة'].contains(data['kind']))text('options','كل خيار أو عنصر في سطر',1500,lines:5),
      if(data['kind']=='مطابقة')text('second','العمود الثاني',1500,lines:5),
      if(data['kind']=='خيارات متعددة')text('correct','رقم الخيار الصحيح (اختياري)',80),
      if(data['kind']=='صح أو خطأ')pick('correct','الإجابة',['','صح','خطأ']),
      if(data['kind']=='تعريف')text('term','المصطلح',120),
      if(data['kind']=='مثال محلول')text('solution','خطوات المثال',1500,lines:4),
      text('answer','نموذج الإجابة المخفي في ورقة الطالب',1000,lines:4),
    ]))),
    if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
    FilledButton.icon(onPressed:save,icon:const Icon(Icons.check),label:const Text('اعتماد النوع')),
  ]));
}
""",encoding='utf-8')
canvas_patch('lib/local_functional.dart',"import 'native_preview/bell/domain.dart' as bell;","import 'native_preview/bell/domain.dart' as bell;\nimport 'question_type_policy.dart';")
canvas_patch('lib/local_functional.dart',"keys([...questionDefaults.keys,...planDefaults.keys]);","keys([...questionDefaults.keys,...planDefaults.keys,'questionTypes']);if(map.containsKey('questionTypes'))map['questionTypes']=QuestionTypePolicy.read(map['questionTypes']);")
canvas_patch('lib/local_functional.dart',"static Map<String,dynamic> examValues(Object? raw)=>read('questions',raw)..remove('mark')","static Map<String,dynamic> examValues(Object? raw)=>read('questions',raw)..remove('questionTypes')..remove('mark')")
canvas_patch('lib/functional_workbench.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'question_type_editor.dart';")
canvas_patch('lib/functional_workbench.dart',"  Future<void> parameters()async{","""  Future<void> questionTypes()async{
    final local=LocalFunctional.read('questions',draft[LocalFunctional.key]);
    final next=await Navigator.of(context).push<List<Map<String,dynamic>>>(MaterialPageRoute(builder:(_)=>QuestionTypeEditor(initial:local['questionTypes'])));
    if(next!=null&&mounted)setLocal({...local,'questionTypes':next});
  }
  Future<void> parameters()async{""")
canvas_patch('lib/functional_workbench.dart',"      if(scope=='lists'||scope=='questions')entry(Icons.settings,","      if(scope=='questions')entry(Icons.quiz_outlined,'بناء أنواع الأسئلة','قوالب خاصة بفروع ودرجات وعناصر أصلية قابلة للطباعة',questionTypes),\n      if(scope=='lists'||scope=='questions')entry(Icons.settings,")
canvas_patch('lib/native_preview/asilati/data.dart',"import '../../local_functional.dart';","import '../../local_functional.dart';\nimport '../../question_type_policy.dart';")
canvas_patch('lib/native_preview/asilati/data.dart',"  Item newQuestion()=>question()..['mark']=LocalFunctional.read('questions',functional)['mark']??10;","""  List<Item> get questionTypes=>QuestionTypePolicy.read(LocalFunctional.read('questions',functional)['questionTypes']);
  Item newQuestion()=>question()..['mark']=LocalFunctional.read('questions',functional)['mark']??10;
  Item newQuestionFromType(String id){
    final p=questionTypes.firstWhere((r)=>r['id']==id,orElse:()=>throw const FormatException('نوع السؤال غير متاح'));
    Item node({required bool root}){
      final q=question()..addAll({'mark':root?p['mark']:p['branchMark'],'language':p['language'],'layout':p['layout'],'answerLines':p['lines'],'answer':p['answer']});
      final kind=p['kind'];
      if(root&&(p['branches'] as int)>0){q['text']=p['prompt'];return q;}
      if(kind=='نص حر'){q['text']=root?p['prompt']:'';}
      else{
        q['elements']=[{'id':uid(),'type':'text','kind':kind,'text':root?p['prompt']:'',
          'options':p['options'],'second':p['second'],'correct':p['correct'],'answer':p['correct'],'term':p['term'],'solution':p['solution'],'layout':'كل عنصر بسطر'}];
      }
      return q;
    }
    final q=node(root:true);
    q['presetId']=id;
    if((p['branches'] as int)>0){
      q['children']=[for(var i=0;i<(p['branches'] as int);i++)node(root:false)];
      q['required']=p['required'];
    }
    return q;
  }""")
canvas_patch('lib/native_preview/asilati/exams.dart'," int editorTab=1;final collapsed=<String>{};",""" Future<void> addQuestion()async{
   final types=widget.store.questionTypes;
   if(types.isEmpty){setState((){checkpoint();qs.add(widget.store.newQuestion());});return;}
   final id=await showDialog<String>(context:context,builder:(c)=>SimpleDialog(title:const Text('اختر نوع السؤال'),children:[
     SimpleDialogOption(onPressed:()=>Navigator.pop(c,''),child:const Text('سؤال فارغ')),
     for(final p in types)SimpleDialogOption(onPressed:()=>Navigator.pop(c,p['id'] as String),child:ListTile(leading:const Icon(Icons.quiz_outlined),title:Text(p['name'] as String),subtitle:Text(p['kind'] as String))),
   ]));
   if(id==null||!mounted)return;
   setState((){checkpoint();qs.add(id.isEmpty?widget.store.newQuestion():widget.store.newQuestionFromType(id));});
 }
 int editorTab=1;final collapsed=<String>{};""")
canvas_patch('lib/native_preview/asilati/exams.dart',"action('إضافة سؤال',Icons.add,()=>setState((){checkpoint();qs.add(widget.store.newQuestion());}))","action('إضافة سؤال',Icons.add,addQuestion)")
(root/'test/question_type_policy_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import '../lib/question_type_policy.dart';
import '../lib/local_functional.dart';
import '../lib/native_preview/asilati/data.dart';

void main(){
 test('custom types produce editable native questions, fresh IDs and correct branch marks',(){
   final p=QuestionTypePolicy.blank('preset_one')..addAll({'name':'اختر','kind':'خيارات متعددة','prompt':'اختر الجواب','options':'أ\\nب','correct':'2','branches':3,'required':2,'branchMark':4});
   final store=Store.memory(functional:{'questionTypes':[p]});
   final q=store.newQuestionFromType('preset_one'),q2=store.newQuestionFromType('preset_one');
   expect(q['id'],isNot(q2['id']));expect(questionMark(q),8);
   final children=items(q['children']);expect(children.length,3);
   expect(children.map((c)=>c['id']).toSet().length,3);
   final element=items(children.first['elements']).single;
   expect(elementText(element),contains('ب'));
   expect(elementText(element,answers:true),contains('الإجابة: 2'));
   final exam=store.newExam()..['questions']=[q];
   expect(Store.validate({...Store.empty(),'exams':[exam]})['exams'],isNotEmpty);
   expect(LocalFunctional.examValues({'questionTypes':[p]}).containsKey('questionTypes'),false);
   p['name']='نوع معدل';expect(q['text'],'اختر الجواب');
 });
 test('invalid type structure and duplicate names rejected',(){
   final p=QuestionTypePolicy.blank('preset_one')..addAll({'name':'نوع','branches':1,'required':2});
   expect(()=>QuestionTypePolicy.read([p]),throwsFormatException);
   p['required']=1;
   expect(()=>QuestionTypePolicy.read([p,{...p,'id':'preset_two'}]),throwsFormatException);
   p['kind']='مطابقة';p['options']='أ\\nب';p['second']='ج';
   expect(()=>QuestionTypePolicy.read([p]),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: configurable native Asilati question types, branch marks and original editor insertion integrated.')


# Khattati: local scheduling rules, exact daily capacities, protected
# dates and per-kind/per-plan durations. No incompatible public fields.
(root/'lib/plan_capacity_policy.dart').write_text("""import 'dart:convert';
class PlanCapacityPolicy {
  static const kinds=['درس','تمهيد','مراجعة الفصل','اختبار الفصل','إثراء'];
  static Map<String,dynamic> read(Object? raw){
    if(raw==null)return {};
    if(raw is! Map||raw.keys.any((k)=>!['dailyCap','compensate','kindPeriods','planPeriods'].contains(k)))throw const FormatException('سياسة جدولة غير صالحة');
    final m=Map<String,dynamic>.from(jsonDecode(jsonEncode(raw)) as Map);
    final cap=m['dailyCap'];if(cap!=null&&(cap is! int||cap<1||cap>6))throw const FormatException('السعة اليومية غير صالحة');
    if(m['compensate']!=null&&m['compensate'] is! bool)throw const FormatException('خيار التعويض غير صالح');
    for(final k in ['kindPeriods','planPeriods']){
      final v=m[k];if(v==null)continue;
      if(v is! Map||v.length>(k=='kindPeriods'?kinds.length:1500))throw const FormatException('أعداد الحصص غير صالحة');
      for(final e in v.entries){
        if(e.key is! String||(k=='kindPeriods'?!kinds.contains(e.key):!RegExp(r'^[a-z0-9_.-]{1,80}$').hasMatch(e.key as String))||e.value is! int||!([1,2].contains(e.value)))throw const FormatException('حصص خطة غير صالحة');
      }
    }
    return m;
  }
  static int periods(Map p,Map policy,int fallback)=>(policy['planPeriods'] as Map?)?[p['id']] as int? ?? (policy['kindPeriods'] as Map?)?[p['kind']] as int? ?? fallback;
}
""",encoding='utf-8')
(root/'lib/plan_capacity_editor.dart').write_text("""import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'plan_capacity_policy.dart';

class PlanCapacityEditor extends StatefulWidget{
  const PlanCapacityEditor({super.key,required this.initial});
  final Object? initial;
  @override State<PlanCapacityEditor> createState()=>_PlanCapacityEditorState();
}
class _PlanCapacityEditorState extends State<PlanCapacityEditor>{
  late final draft=PlanCapacityPolicy.read(widget.initial);
  late final kind=Map<String,int>.from(draft['kindPeriods'] as Map? ?? {});
  late final individual=Map<String,int>.from(draft['planPeriods'] as Map? ?? {});
  late final Future<List<Map<String,dynamic>>> source=load();
  Future<List<Map<String,dynamic>>> load()async=>(jsonDecode(await rootBundle.loadString('assets/khattati/catalog.json')) as List).cast<Map<String,dynamic>>();
  int grade=1;String query='';String error='';
  Widget choice(String label,int? value,ValueChanged<int?> set)=>ListTile(title:Text(label),trailing:DropdownButton<int>(value:value??0,items:const [DropdownMenuItem(value:0,child:Text('الأصل')),DropdownMenuItem(value:1,child:Text('١')),DropdownMenuItem(value:2,child:Text('٢'))],onChanged:(v)=>set(v==0?null:v)));
  void put(Map<String,int> map,String key,int? value)=>setState((){if(value==null){map.remove(key);}else{map[key]=value;}});
  void save(){try{Navigator.pop(context,PlanCapacityPolicy.read({...draft,'kindPeriods':kind,'planPeriods':individual}));}catch(e){setState(()=>error=e.toString());}}
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('سعة الجدولة وحصص الخطط')),body:ListView(padding:const EdgeInsets.all(12),children:[
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[
      const Text('هذه القيود محلية وتطبق على الجدولة الفعلية في معاينة خطتي، دون تعديل إنجاز المعلم أو مواعيده السابقة تلقائياً.'),
      ListTile(title:const Text('أقصى حصص المادة في اليوم'),trailing:DropdownButton<int>(value:draft['dailyCap'] as int? ?? 0,items:[const DropdownMenuItem(value:0,child:Text('حسب الأصل')),for(var i=1;i<=6;i++)DropdownMenuItem(value:i,child:Text('$i'))],onChanged:(v)=>setState((){if(v==0){draft.remove('dailyCap');}else{draft['dailyCap']=v;}}))),
      SwitchListTile(title:const Text('تعويض الحصص الواقعة في العطلات ضمن الأسبوع إن أمكن'),value:draft['compensate']==true,onChanged:(v)=>setState(()=>draft['compensate']=v)),
      const Text('المواعيد المثبتة محمية عند إعادة التوزيع.'),
    ]))),
    Card(child:Column(children:[const ListTile(leading:Icon(Icons.category_outlined),title:Text('حصص كل نوع من الخطط')),for(final k in PlanCapacityPolicy.kinds)choice(k,kind[k],(v)=>put(kind,k,v))])),
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[
      const ListTile(leading:Icon(Icons.edit_calendar_outlined),title:Text('استثناء حصص خطة محددة')),
      DropdownButtonFormField<int>(initialValue:grade,decoration:const InputDecoration(labelText:'الصف'),items:[for(var i=1;i<=6;i++)DropdownMenuItem(value:i,child:Text('الصف $i'))],onChanged:(v){if(v!=null)setState(()=>grade=v);}),
      TextField(decoration:const InputDecoration(labelText:'ابحث في الخطط الأصلية'),onChanged:(v)=>setState(()=>query=v.trim())),
      FutureBuilder<List<Map<String,dynamic>>>(future:source,builder:(c,s){
        if(s.hasError)return Text(s.error.toString());
        if(!s.hasData)return const CircularProgressIndicator();
        final matches=s.data!.where((p)=>p['grade']==grade&&p['title'].toString().contains(query)).toList();
        return Column(children:[Text('${matches.length} خطة • ${individual.length} استثناء محفوظ'),for(final p in matches.take(40))choice(p['title'].toString(),individual[p['id']],(v)=>put(individual,p['id'] as String,v)),if(matches.length>40)const Text('اعرض بقية الخطط بتضييق البحث.')]);
      }),
    ]))),
    if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
  ]),bottomNavigationBar:SafeArea(child:Padding(padding:const EdgeInsets.all(12),child:FilledButton.icon(onPressed:save,icon:const Icon(Icons.save),label:const Text('اعتماد قواعد السعة')))));
}
""",encoding='utf-8')
canvas_patch('lib/local_functional.dart',"import 'native_preview/bell/domain.dart' as bell;","import 'native_preview/bell/domain.dart' as bell;\nimport 'plan_capacity_policy.dart';")
canvas_patch('lib/local_functional.dart',"keys(searchDefaults.keys);choice('searchMode'","keys([...searchDefaults.keys,'capacityPolicy']);if(map.containsKey('capacityPolicy'))map['capacityPolicy']=PlanCapacityPolicy.read(map['capacityPolicy']);choice('searchMode'")
canvas_patch('lib/functional_workbench.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'plan_capacity_editor.dart';")
canvas_patch('lib/functional_workbench.dart',"  Future<void> parameters()async{","""  Future<void> capacity()async{
    final local=LocalFunctional.read('khattati',draft[LocalFunctional.key]);
    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>PlanCapacityEditor(initial:local['capacityPolicy'])));
    if(result!=null&&mounted)setLocal({...local,'capacityPolicy':result});
  }
  Future<void> parameters()async{""")
canvas_patch('lib/functional_workbench.dart',"      if(scope=='khattati')entry(Icons.menu_book,'تحرير محتوى الخطط'","      if(scope=='khattati')entry(Icons.edit_calendar_outlined,'سعة الجدولة وحصص الخطط','حصص النوع والخطة اليومية والتعويض',capacity),\n      if(scope=='khattati')entry(Icons.menu_book,'تحرير محتوى الخطط'")
canvas_patch('lib/native_preview/khattati/model.dart',"DateTime? end,Map<String,int> reserved=const {}","DateTime? end,Map<String,int> reserved=const {},int? dailyCap,bool compensate=false")
canvas_patch('lib/native_preview/khattati/model.dart',"      weekly > 20)","      weekly > 20||dailyCap!=null&&(dailyCap<1||dailyCap>6))")
canvas_patch('lib/native_preview/khattati/model.dart',"    var used=0;\n    for(var offset=0;offset<7;offset++)","    var used=0;\n    final perDay=<String,int>{};\n    for(var offset=0;offset<7;offset++)")
canvas_patch('lib/native_preview/khattati/model.dart',"if (!day.isBefore(DateTime(start.year, start.month, start.day)) && (end==null||!day.isAfter(end)) && !holidays.contains(dayKey(day))) {result.add(day);used++;}","""final key=dayKey(day);
      if (!day.isBefore(DateTime(start.year, start.month, start.day)) && (end==null||!day.isAfter(end)) && !holidays.contains(key)&&(dailyCap==null||(reserved[key]??0)+(perDay[key]??0)<dailyCap)) {result.add(day);used++;perDay[key]=(perDay[key]??0)+1;}""")
canvas_patch('lib/native_preview/khattati/model.dart',"  }\n  return result;\n}\n\nbool validState","""    if(compensate){
      for(final offset in offsets){
        final day=DateTime(weekStart.year,weekStart.month,weekStart.day+offset),key=dayKey(day);
        if(day.isBefore(DateTime(start.year,start.month,start.day))||end!=null&&day.isAfter(end)||holidays.contains(key))continue;
        while(result.length<count&&used<weekly&&(reserved[key]??0)+(perDay[key]??0)<(dailyCap??weekly)){
          result.add(day);used++;perDay[key]=(perDay[key]??0)+1;
        }
      }
    }
  }
  result.sort();
  return result;
}

bool validState""")
canvas_patch('lib/native_preview/khattati/model.dart',"['done', 'favorite']","['done', 'favorite','pinned']")
canvas_patch('lib/native_preview/khattati/planner.dart',"import '../../plan_rules.dart';","import '../../plan_rules.dart';\nimport '../../plan_capacity_policy.dart';")
canvas_patch('lib/native_preview/khattati/planner.dart',"  String get paper=>rules.paper","""  Map<String,dynamic> get capacityPolicy=>PlanCapacityPolicy.read(LocalFunctional.read('khattati',widget.design[LocalFunctional.key])['capacityPolicy']);
  int planPeriods(Obj p)=>PlanCapacityPolicy.periods(p,capacityPolicy,rules.periodsFor(p));
  bool protectedPlan(Obj p)=>entry(p)['pinned']==true||(rules.preserveDone&&entry(p)['done']==true);
  String get paper=>rules.paper""")
p=root/'lib/native_preview/khattati/planner.dart'
s=p.read_text(encoding='utf-8')
# Keep fallback in planPeriods itself.
s=s.replace('rules.periodsFor(p)','planPeriods(p)').replace('capacityPolicy,planPeriods(p)','capacityPolicy,rules.periodsFor(p)')
p.write_text(s,encoding='utf-8')
canvas_patch('lib/native_preview/khattati/planner.dart',"    final ds = dates(p);\n    final slots = planPeriods(p);","    final ds = dates(p);\n    final slots = planPeriods(p);\n    var pinned=entry(p)['pinned']==true;\n    if(ds.length>slots)ds.removeRange(slots,ds.length);")
canvas_patch('lib/native_preview/khattati/planner.dart',"              for (var i = 0; i < slots; i++)","              SwitchListTile(title:const Text('تثبيت الموعد عند إعادة التوزيع'),value:pinned,onChanged:(v)=>refresh(()=>pinned=v)),\n              for (var i = 0; i < slots; i++)")
canvas_patch('lib/native_preview/khattati/planner.dart',"                update(p, 'dates', []);","                final e=state['entries'][entryKey(state,p,sec)]??=<String,dynamic>{};e['dates']=<String>[];e['pinned']=false;persist();")
canvas_patch('lib/native_preview/khattati/planner.dart',"                update(p, 'dates', ds);","""                final cap=capacityPolicy['dailyCap'] as int?;
                if(cap!=null){
                  final counts=<String,int>{};
                  for(final d in [...ds,for(final other in list)if(other['id']!=p['id'])...dates(other)]){counts[d]=(counts[d]??0)+1;}
                  if(ds.any((d)=>(counts[d]??0)>cap)){notice('تجاوز السعة اليومية');return;}
                }
                if(pinned&&ds.length!=slots){notice('حدد جميع حصص الخطة قبل تثبيت الموعد');return;}
                final e=state['entries'][entryKey(state,p,sec)]??=<String,dynamic>{};e['dates']=ds;e['pinned']=pinned;persist();""")
canvas_patch('lib/native_preview/khattati/planner.dart',"final pending=list.where((p)=>!rules.preserveDone||entry(p)['done']!=true).toList();","final pending=list.where((p)=>!protectedPlan(p)).toList();")
canvas_patch('lib/native_preview/khattati/planner.dart',"final reserved=<String,int>{};if(rules.preserveDone){for(final p in list.where((p)=>entry(p)['done']==true)){for(final d in dates(p)){reserved[d]=(reserved[d]??0)+1;}}}","final reserved=<String,int>{};for(final p in list.where(protectedPlan)){for(final d in dates(p)){reserved[d]=(reserved[d]??0)+1;}}")
canvas_patch('lib/native_preview/khattati/planner.dart',"end:rules.end,reserved:reserved);","end:rules.end,reserved:reserved,dailyCap:capacityPolicy['dailyCap'] as int?,compensate:capacityPolicy['compensate']==true);")
canvas_patch('lib/native_preview/khattati/planner.dart',"'يحل التوزيع محل مواعيد هذه الشعبة للعام النشط.'","'يعيد توزيع المواعيد غير المثبتة لهذه الشعبة في العام النشط.'")
(root/'test/plan_capacity_policy_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import '../lib/plan_capacity_policy.dart';
import '../lib/local_functional.dart';
import '../lib/native_preview/khattati/model.dart';

void main(){
 test('specific plan duration overrides kind defaults without modifying catalog',(){
   final policy=PlanCapacityPolicy.read({'dailyCap':2,'compensate':true,'kindPeriods':{'إثراء':2},'planPeriods':{'g1_special':1}});
   expect(PlanCapacityPolicy.periods({'id':'g1_special','kind':'إثراء'},policy,2),1);
   expect(PlanCapacityPolicy.periods({'id':'other','kind':'إثراء'},policy,1),2);
   expect(LocalFunctional.read('khattati',{'capacityPolicy':policy})['capacityPolicy'],policy);
   expect(()=>PlanCapacityPolicy.read({'dailyCap':0}),throwsFormatException);
 });
 test('capacity, pinned reservations and holiday compensation respect weekly and daily limits',(){
   final start=DateTime(2026,12,6),end=DateTime(2026,12,10);
   final result=weeklySchedule(start,4,{7,1,2,3,4},5,holidays:{'2026-12-07'},end:end,reserved:{'2026-12-06':1},dailyCap:2,compensate:true);
   final counts=<String,int>{'2026-12-06':1};
   for(final d in result){final key=dayKey(d);counts[key]=(counts[key]??0)+1;}
   expect(result.length,4);expect(counts.values.every((v)=>v<=2),true);
   expect(counts.containsKey('2026-12-07'),false);
   expect(result,orderedEquals(result.toList()..sort()));
 });
}
""",encoding='utf-8')
print('Studio: Khattati per-kind/per-plan duration, pinned schedules and compensated daily capacity integrated.')


# Version metadata travels with the existing book identity. Never replace
# the book ID, parent, downloaded bytes, annotations, or reading progress.
# Restoration edits the source metadata only; it does not publish or download.
for name in ['lib/library_catalog.dart','preview_modules/library/lib/models/library_catalog.dart']:
    canvas_patch(name,"  static bool isColor(Object? c)", """  static List<Map<String,dynamic>> bookVersions(Object? raw){
    if(raw==null)return [];
    if(raw is! List||raw.length>20)throw const FormatException('سجل إصدارات غير صالح');
    final result=<Map<String,dynamic>>[],seen=<String>{};
    for(final value in raw){
      if(value is! Map||value.length!=4||!const {'edition','url','coverUrl','at'}.containsAll(value.keys))throw const FormatException('إصدار كتاب غير صالح');
      final e=Map<String,dynamic>.from(value);
      for(final k in ['url','coverUrl']){
        final v=e[k];
        if(v is! String||v.length>2500||v.isNotEmpty&&!validWebUrl(v))throw const FormatException('رابط إصدار غير صالح');
      }
      if(e['edition'] is! String||(e['edition'] as String).length>100||e['at'] is! String||DateTime.tryParse(e['at'] as String)==null)throw const FormatException('بيانات إصدار غير صالحة');
      if(!seen.add(jsonEncode([e['edition'],e['url'],e['coverUrl']])))throw const FormatException('إصدار مكرر');
      result.add(e);
    }
    return result;
  }
  static Map<String,dynamic> changeBookSource(Map original,{required String url,required String cover,required String edition,required DateTime at}){
    final next=Map<String,dynamic>.from(jsonDecode(jsonEncode(original)) as Map);
    if(url.length>2500||cover.length>2500||edition.length>100||url.isNotEmpty&&!validWebUrl(url)||cover.isNotEmpty&&!validWebUrl(cover))throw const FormatException('مصدر أو إصدار غير صالح');
    final oldUrl=(original['url']??'').toString(),oldCover=(original['coverUrl']??'').toString(),oldEdition=(original['edition']??'').toString();
    final versions=bookVersions(original['versions']);
    if(oldUrl!=url||oldCover!=cover||oldEdition!=edition){
      versions.removeWhere((v)=>v['url']==url&&v['coverUrl']==cover&&v['edition']==edition||v['url']==oldUrl&&v['coverUrl']==oldCover&&v['edition']==oldEdition);
      if(oldUrl.isNotEmpty||oldCover.isNotEmpty||oldEdition.isNotEmpty)versions.insert(0,{'url':oldUrl,'coverUrl':oldCover,'edition':oldEdition,'at':at.toUtc().toIso8601String()});
      if(versions.length>20)versions.removeRange(20,versions.length);
    }
    next.addAll({'url':url,'coverUrl':cover,'edition':edition,'versions':versions});
    return next;
  }
  static bool isColor(Object? c)""")
    canvas_patch(name,"      if (!subjectIds.contains(b['subjectId'])) throw const FormatException('كتاب بلا مادة');","""      if (!subjectIds.contains(b['subjectId'])) throw const FormatException('كتاب بلا مادة');
      bookVersions(b['versions']);
      if(b['edition']!=null&&(b['edition'] is! String||(b['edition'] as String).length>100))throw const FormatException('طبعة غير صالحة');
      final cover=b['coverUrl'];if(b.containsKey('versions')&&cover!=null&&(cover is! String||cover.length>2500||cover.isNotEmpty&&!validWebUrl(cover)))throw const FormatException('رابط غلاف غير صالح');""")
canvas_patch('lib/catalog_editor.dart',"desc=TextEditingController(text:'${item['description']??''}');String status='';bool busy=false;","desc=TextEditingController(text:'${item['description']??''}'),edition=TextEditingController(text:'${item['edition']??''}');String status='';bool busy=false;")
canvas_patch('lib/catalog_editor.dart',"name.dispose();url.dispose();cover.dispose();desc.dispose();super.dispose();","name.dispose();url.dispose();cover.dispose();desc.dispose();edition.dispose();super.dispose();")
canvas_patch('lib/catalog_editor.dart',"if(widget.group=='books'){item['title']=name.text.trim();item['url']=url.text.trim();item['coverUrl']=cover.text.trim();}","""if(widget.group=='books'){
      try{
        final next=LibraryCatalog.changeBookSource(item,url:url.text.trim(),cover:cover.text.trim(),edition:edition.text.trim(),at:DateTime.now());
        item..clear()..addAll(next);item['title']=name.text.trim();
      }catch(e){setState(()=>status=e.toString());return;}
    }""")
canvas_patch('lib/catalog_editor.dart',"TextField(controller:cover,decoration:const InputDecoration(labelText:'رابط الغلاف')),","""TextField(controller:cover,decoration:const InputDecoration(labelText:'رابط الغلاف')),
      TextField(controller:edition,maxLength:100,decoration:const InputDecoration(labelText:'الطبعة أو إصدار المنهج')),
      Card(child:Column(children:[
        const ListTile(leading:Icon(Icons.history),title:Text('سجل المصادر السابقة'),subtitle:Text('استعادة رابط الكتاب وغلافه فقط مع إبقاء معرفه وسجلاته. لن يتم تنزيل أو نشر ملف تلقائياً.')),
        for(final version in LibraryCatalog.bookVersions(item['versions']))ListTile(title:Text((version['edition'] as String).isEmpty?'مصدر سابق':version['edition'] as String),subtitle:Text('${version['at']}\\n${version['url']}',maxLines:3,overflow:TextOverflow.ellipsis),trailing:IconButton(tooltip:'استعادة هذا المصدر في المسودة',icon:const Icon(Icons.restore),onPressed:()=>setState((){url.text=version['url'] as String;cover.text=version['coverUrl'] as String;edition.text=version['edition'] as String;status='استعيدت بيانات المصدر في المحرر؛ احفظ لاعتمادها.';}))),
      ])),
""")
# Expose the active edition in the actual embedded book cards without
# changing the reading/download identities or personal bookmark keys.
# Keep UI enhancement in the owner editor to avoid inconsistent labels and
# wrapping the reader's existing navigation; both catalog models validate.
(root/'test/library_version_history_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import '../lib/library_catalog.dart';

void main(){
 test('source replacement and restore retain identity and previous version metadata',(){
   final original={'id':'book_1','subjectId':'math','title':'رياضيات','order':0,'url':'https://example.org/v1.pdf','coverUrl':'https://example.org/v1.png','edition':'١'};
   final newer=LibraryCatalog.changeBookSource(original,url:'https://example.org/v2.pdf',cover:'https://example.org/v2.png',edition:'٢',at:DateTime.utc(2026,12,3));
   expect(newer['id'],original['id']);expect(newer['subjectId'],original['subjectId']);
   expect((newer['versions'] as List).single['url'],original['url']);
   expect(original.containsKey('versions'),false);
   final old=(newer['versions'] as List).single as Map;
   final restored=LibraryCatalog.changeBookSource(newer,url:old['url'],cover:old['coverUrl'],edition:old['edition'],at:DateTime.utc(2026,12,4));
   expect(restored['url'],original['url']);expect(restored['edition'],'١');
   expect((restored['versions'] as List).single['edition'],'٢');
   expect(()=>LibraryCatalog.changeBookSource(original,url:'file:///private.pdf',cover:'',edition:'',at:DateTime.now()),throwsFormatException);
   expect(()=>LibraryCatalog.bookVersions([old,old]),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: safe curriculum source edition history and restoration integrated into original catalog editor.')


# Create actual executable custom buttons in the original section workspace.
# The manager-only contract is stored inside the section draft, backed up
# with the existing design, and excluded from incompatible public builds.
(root/'lib/native_custom_controls.dart').write_text("""import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:madrasati_cards/native_element.dart';
import 'native_actions.dart';

class NativeCustomControls{
  static const key='nativeCustomControls';
  static const variants=<String,String>{'filled':'ممتلئ','tonal':'هادئ','outlined':'بإطار','text':'نصي','icon':'أيقونة فقط','card':'بطاقة وظيفية','tile':'عنصر قائمة وظيفي'};
  static const icons=<String,IconData>{'star':Icons.star_outline,'book':Icons.menu_book_outlined,'calendar':Icons.calendar_today_outlined,'chart':Icons.analytics_outlined,'folder':Icons.folder_outlined,'edit':Icons.edit_outlined,'plus':Icons.add,'link':Icons.link};
  static List<Map<String,dynamic>> read(Object? raw){
    if(raw==null)return [];
    if(raw is! List||raw.length>12)throw const FormatException('الحد الأقصى ١٢ عنصراً مخصصاً في القسم');
    final rows=(jsonDecode(jsonEncode(raw)) as List).cast<Map<String,dynamic>>();
    final ids=<String>{};
    for(final c in rows){
      if((c.length<6||c.length>9)||!const {'id','label','color','icon','visible','actions','placement','variant','description'}.containsAll(c.keys)||c['id'] is! String||!RegExp(r'^custom_[a-z0-9_]{1,40}$').hasMatch(c['id'] as String)||!ids.add(c['id'] as String)||c['label'] is! String||(c['label'] as String).trim().isEmpty||(c['label'] as String).length>60||c['color'] is! String||!RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(c['color'] as String)||!icons.containsKey(c['icon'])||c['visible'] is! bool)throw const FormatException('عنصر مخصص غير صالح');
      if(c.containsKey('variant')&&!variants.containsKey(c['variant']))throw const FormatException('نوع عنصر غير مدعوم');
      if(c.containsKey('description')&&(c['description'] is! String||(c['description'] as String).length>120))throw const FormatException('وصف عنصر غير صالح');
      final steps=NativeActionSequence.read(c['actions'],NativeActions.targets);
      if(steps.last['type']!='route')throw const FormatException('العنصر المخصص يحتاج وجهة مسجلة');
      final placement=c['placement']??'home';
      if(placement is! String||placement!='home'&&!NativeActions.targets.containsKey(placement))throw const FormatException('موضع عنصر غير مسجل');
      if(placement!='home'&&NativeActions.resolve(placement)==NativeActions.resolve(steps.last['target'] as String))throw const FormatException('لا يمكن فتح الشاشة نفسها من العنصر');
    }
    return rows;
  }
  static List<Map<String,dynamic>> forScope(Object? raw,String scope){
    final rows=read(raw);
    if(rows.any((r)=>r['placement']!=null&&r['placement']!='home'&&!(r['placement'] as String).startsWith('$scope/')))throw const FormatException('موضع العنصر لا ينتمي إلى القسم');
    return rows;
  }
  static bool onScreen(Map r,String scope,String? tool){
    final placement=r['placement']??'home';
    if(placement=='home')return tool==null;
    final current='$scope/$tool';
    return tool!=null&&NativeActions.targets.containsKey(current)&&NativeActions.resolve(placement as String)==NativeActions.resolve(current);
  }
  static bool isPanel(Map row)=>['card','tile'].contains(row['variant']);
  static Widget button(Map r,VoidCallback? action){
    final color=Color(0xff000000|int.parse((r['color'] as String).substring(1),radix:16));
    final foreground=ThemeData.estimateBrightnessForColor(color)==Brightness.dark?Colors.white:Colors.black;
    final icon=Icon(icons[r['icon']]),label=Text(r['label'] as String);
    if(isPanel(r)){
      final description=(r['description'] as String? ?? '').trim();
      final tile=ListTile(
        enabled:action!=null,onTap:action,visualDensity:VisualDensity.compact,
        contentPadding:const EdgeInsets.symmetric(horizontal:10),
        leading:CircleAvatar(radius:17,backgroundColor:color.withValues(alpha:.14),child:Icon(icons[r['icon']],color:action==null?null:color,size:20)),
        title:Text(r['label'] as String,maxLines:1,overflow:TextOverflow.ellipsis),
        subtitle:description.isEmpty?null:Text(description,maxLines:1,overflow:TextOverflow.ellipsis),
        trailing:const Icon(Icons.chevron_left,size:18),
      );
      return SizedBox(width:212,height:72,child:r['variant']=='card'?Card(margin:EdgeInsets.zero,clipBehavior:Clip.antiAlias,child:tile):Material(type:MaterialType.transparency,child:tile));
    }
    return switch(r['variant']??'filled'){
      'tonal'=>FilledButton.tonalIcon(style:FilledButton.styleFrom(backgroundColor:color.withValues(alpha:.18),foregroundColor:color),onPressed:action,icon:icon,label:label),
      'outlined'=>OutlinedButton.icon(style:OutlinedButton.styleFrom(foregroundColor:color,side:BorderSide(color:color)),onPressed:action,icon:icon,label:label),
      'text'=>TextButton.icon(style:TextButton.styleFrom(foregroundColor:color),onPressed:action,icon:icon,label:label),
      'icon'=>IconButton(tooltip:r['label'] as String,style:IconButton.styleFrom(foregroundColor:color),onPressed:action,icon:icon),
      _=>FilledButton.icon(style:FilledButton.styleFrom(backgroundColor:color,foregroundColor:foreground),onPressed:action,icon:icon,label:label),
    };
  }
  static String elementId(String scope,String id)=>'native/$scope/custom/$id';
  static Map<String,dynamic> duplicate(Map c,String id){
    final cloned=Map<String,dynamic>.from(jsonDecode(jsonEncode(c)) as Map)..['id']=id;
    read([cloned]);return cloned;
  }
}

class CustomControlEditor extends StatefulWidget{
  const CustomControlEditor({super.key,required this.initial,required this.styles,required this.scope,required this.routes});
  final Object? initial;
  final Map<String,dynamic> styles;
  final String scope;
  final Map<String,String> routes;
  @override State<CustomControlEditor> createState()=>_CustomControlEditorState();
}
class _CustomControlEditorState extends State<CustomControlEditor>{
  late List<Map<String,dynamic>> rows=NativeCustomControls.forScope(widget.initial,widget.scope);
  late Map<String,dynamic> styles=Map<String,dynamic>.from(jsonDecode(jsonEncode(widget.styles)) as Map);
  String nextId(){for(var i=1;;i++){final id='custom_$i';if(!rows.any((r)=>r['id']==id)&&!styles.containsKey(NativeCustomControls.elementId(widget.scope,id)))return id;}}
  void duplicate(Map<String,dynamic> r){
    if(rows.length>=12)return;
    final id=nextId(),copy=NativeCustomControls.duplicate(r,id);
    final old=NativeCustomControls.elementId(widget.scope,r['id'] as String),fresh=NativeCustomControls.elementId(widget.scope,id);
    setState((){
      rows.insert(rows.indexOf(r)+1,copy);
      if(styles[old] is Map)styles[fresh]=jsonDecode(jsonEncode(styles[old]));
    });
  }
  Future<void> edit([Map<String,dynamic>? original])async{
    if(widget.routes.isEmpty)return;
    final c=original==null?<String,dynamic>{'id':nextId(),'label':'','color':'#176B59','icon':'star','visible':true,'placement':'home','variant':'filled','description':'','actions':[{'type':'route','target':widget.routes.keys.first}]}:Map<String,dynamic>.from(jsonDecode(jsonEncode(original)) as Map);
    final result=await showDialog<Map<String,dynamic>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,refresh){
      final actions=(jsonDecode(jsonEncode(c['actions'])) as List).cast<Map<String,dynamic>>();
      final route=actions.last['target'] as String;
      final options={...widget.routes,if(!widget.routes.containsKey(route))route:'غير متاح حالياً: '+(NativeActions.targets[route]??route)};
      final placements={'home':'واجهة القسم الرئيسية',for(final e in NativeActions.targets.entries)if(e.key.startsWith(widget.scope+'/'))e.key:e.value};
      final placement=(c['placement']??'home') as String;
      return AlertDialog(title:const Text('خصائص العنصر المخصص'),content:SizedBox(width:440,child:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        TextFormField(initialValue:c['label'] as String,maxLength:60,decoration:const InputDecoration(labelText:'عنوان العنصر'),onChanged:(v)=>refresh(()=>c['label']=v)),
        DropdownButtonFormField<String>(initialValue:c['icon'] as String,decoration:const InputDecoration(labelText:'الأيقونة'),items:[for(final e in NativeCustomControls.icons.entries)DropdownMenuItem(value:e.key,child:Icon(e.value))],onChanged:(v){if(v!=null)refresh(()=>c['icon']=v);}),
        Wrap(spacing:8,runSpacing:6,children:[for(final hex in ['#176B59','#356BD3','#8056C5','#B74772','#A66E20','#168391','#475569','#B91C1C'])ChoiceChip(label:CircleAvatar(backgroundColor:Color(0xff000000|int.parse(hex.substring(1),radix:16)),radius:10),selected:c['color']==hex,onSelected:(_)=>refresh(()=>c['color']=hex))]),
        DropdownButtonFormField<String>(initialValue:placements.containsKey(placement)?placement:'home',decoration:const InputDecoration(labelText:'الشاشة التي يظهر فيها الزر'),isExpanded:true,items:[for(final e in placements.entries)DropdownMenuItem(value:e.key,child:Text(e.value,overflow:TextOverflow.ellipsis))],onChanged:(v){if(v!=null)refresh(()=>c['placement']=v);}),
        DropdownButtonFormField<String>(initialValue:(c['variant']??'filled') as String,decoration:const InputDecoration(labelText:'نوع العنصر'),items:[for(final e in NativeCustomControls.variants.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v){if(v!=null)refresh(()=>c['variant']=v);}),
        if(NativeCustomControls.isPanel(c))TextFormField(initialValue:(c['description']??'') as String,maxLength:120,decoration:const InputDecoration(labelText:'الوصف المختصر'),onChanged:(v)=>c['description']=v),
        SwitchListTile(title:const Text('إظهار العنصر'),value:c['visible']==true,onChanged:(v)=>refresh(()=>c['visible']=v)),
        const Divider(),const Text('الإجراءات قبل فتح الوظيفة'),
        for(var i=0;i<actions.length-1;i++)Card(child:Column(children:[
          Row(children:[Expanded(child:Text(actions[i]['type']=='confirm'?'تأكيد':'رسالة')),IconButton(onPressed:i==0?null:()=>refresh((){final step=actions.removeAt(i);actions.insert(i-1,step);c['actions']=actions;}),icon:const Icon(Icons.arrow_upward)),IconButton(tooltip:'نقل الإجراء إلى الأسفل',onPressed:i>=actions.length-2?null:()=>refresh((){final step=actions.removeAt(i);actions.insert(i+1,step);c['actions']=actions;}),icon:const Icon(Icons.arrow_downward)),IconButton(onPressed:()=>refresh((){actions.removeAt(i);c['actions']=actions;}),icon:const Icon(Icons.delete_outline))]),
          TextFormField(key:ValueKey('step-$i-'+actions[i]['type']),initialValue:actions[i]['text'] as String,maxLength:240,decoration:const InputDecoration(labelText:'نص الإجراء'),onChanged:(v){actions[i]['text']=v;c['actions']=actions;}),
        ])),
        Wrap(spacing:6,children:[
          TextButton.icon(onPressed:actions.length>=6?null:()=>refresh((){actions.insert(actions.length-1,{'type':'confirm','text':'هل تريد المتابعة؟'});c['actions']=actions;}),icon:const Icon(Icons.check_circle_outline),label:const Text('تأكيد')),
          TextButton.icon(onPressed:actions.length>=6?null:()=>refresh((){actions.insert(actions.length-1,{'type':'message','text':'رسالة توضيحية'});c['actions']=actions;}),icon:const Icon(Icons.message_outlined),label:const Text('رسالة')),
        ]),
        DropdownButtonFormField<String>(initialValue:route,isExpanded:true,decoration:const InputDecoration(labelText:'الوظيفة الأصلية النهائية'),items:[for(final e in options.entries)DropdownMenuItem(value:e.key,child:Text(e.value,overflow:TextOverflow.ellipsis))],onChanged:(v){if(v!=null)refresh((){actions[actions.length-1]={'type':'route','target':v};c['actions']=actions;});}),
      ]))),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:(c['label'] as String).trim().isEmpty?null:(){try{Navigator.pop(ctx,NativeCustomControls.forScope([c],widget.scope).single);}catch(e){ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(e.toString())));}},child:const Text('اعتماد العنصر'))]);
    }));
    if(result==null||!mounted)return;
    setState((){if(original==null){rows.add(result);}else{rows[rows.indexOf(original)]=result;}});
  }
  Future<void> remove(Map<String,dynamic> r)async{
    final ok=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('حذف العنصر المخصص؟'),content:const Text('لا تُحذف الوظيفة الأصلية أو أي سجل.'),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('حذف'))]));
    if(ok==true&&mounted)setState((){rows.remove(r);styles.remove(NativeCustomControls.elementId(widget.scope,r['id'] as String));});
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('عناصر القسم المخصصة')),body:Column(children:[
    const Padding(padding:EdgeInsets.all(12),child:Text('أزرار وبطاقات وعناصر قائمة وظيفية داخل معاينة القسم. اسحب لترتيبها أو انسخها مع جميع خصائصها وإجراءاتها.')),
    Expanded(child:ReorderableListView.builder(itemCount:rows.length,onReorder:(from,to)=>setState((){if(to>from)to--;rows.insert(to,rows.removeAt(from));}),itemBuilder:(c,i){
      final r=rows[i];
      return Card(key:ValueKey(r['id']),child:ListTile(leading:CircleAvatar(backgroundColor:Color(0xff000000|int.parse((r['color'] as String).substring(1),radix:16)),child:Icon(NativeCustomControls.icons[r['icon']],color:Colors.white)),title:Text(r['label'] as String),subtitle:Text(r['visible']==true?'ظاهر • '+NativeActions.targets[(r['actions'] as List).last['target']]!:'مخفي'),onTap:()=>edit(r),trailing:Row(mainAxisSize:MainAxisSize.min,children:[IconButton(tooltip:'نسخ العنصر والوظيفة',onPressed:rows.length>=12?null:()=>duplicate(r),icon:const Icon(Icons.copy)),IconButton(tooltip:'حذف العنصر',onPressed:()=>remove(r),icon:const Icon(Icons.delete_outline))])));
    })),
    Padding(padding:const EdgeInsets.all(12),child:FilledButton.tonalIcon(onPressed:rows.length>=12||widget.routes.isEmpty?null:()=>edit(),icon:const Icon(Icons.add),label:const Text('إنشاء عنصر جديد'))),
  ]),bottomNavigationBar:SafeArea(child:Padding(padding:const EdgeInsets.all(12),child:FilledButton.icon(onPressed:()=>Navigator.pop(context,{'rows':NativeCustomControls.forScope(rows,widget.scope),'styles':styles}),icon:const Icon(Icons.save),label:const Text('اعتماد العناصر')))));
}
""",encoding='utf-8')
# Draft validation and publication gate. Do not export unsupported controls.
canvas_patch('lib/design_contract.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'native_custom_controls.dart';")
canvas_patch('lib/design_contract.dart',"LocalFunctional.read(e.key as String,v[LocalFunctional.key]);","LocalFunctional.read(e.key as String,v[LocalFunctional.key]);NativeCustomControls.forScope(v[NativeCustomControls.key],e.key as String);")
canvas_patch('lib/appearance_design.dart',"import 'native_actions.dart';","import 'native_actions.dart';\nimport 'native_custom_controls.dart';")
canvas_patch('lib/appearance_design.dart',"section.remove(LocalFunctional.key);","section.remove(LocalFunctional.key);section.remove(NativeCustomControls.key);")
canvas_patch('lib/appearance_editor.dart',"import 'native_preview/native_section.dart';","import 'native_preview/native_section.dart';\nimport 'native_custom_controls.dart';\nimport 'native_actions.dart';")
canvas_patch('lib/appearance_editor.dart',"appearance:profile,liveAppearance:()=>profile,designWorkspace:true,","appearance:profile,liveAppearance:()=>profile,designWorkspace:true,liveCustomControls:customRowsFor,")
canvas_patch('lib/appearance_editor.dart',"  void changeElements(Map<String,dynamic> next){","""  List<Map<String,dynamic>> customRowsFor(String scope)=>NativeCustomControls.forScope(((doc['sections'] as Map? ?? {})[scope] as Map?)?[NativeCustomControls.key],scope);
  List<Map<String,dynamic>> get customRows=>customRowsFor(widget.scope);
  Future<void> addCustomControls()async{
    final sections=doc['sections'] as Map? ?? {};
    final routes={for(final e in NativeActions.targets.entries)if(NativeActions.enabled(e.key,Map<String,dynamic>.from(sections[e.key.split('/').first] as Map? ?? {})))e.key:e.value};
    final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>CustomControlEditor(initial:customRows,styles:individual,scope:widget.scope,routes:routes)));
    if(next!=null&&mounted){
      try{
        final rows=NativeCustomControls.forScope(next['rows'],widget.scope),styles=AppearanceDesign.readElements(next['styles']);
        change((){final sections=(doc['sections']??=<String,dynamic>{}) as Map;final section=(sections[widget.scope]??=<String,dynamic>{}) as Map;section[NativeCustomControls.key]=rows;doc['elementAppearance']=styles;});
      }catch(e){ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(e.toString())));}
    }
  }
  void changeElements(Map<String,dynamic> next){""")
canvas_patch('lib/appearance_editor.dart',"Icon(Icons.dashboard_customize,color:sectionColor),const SizedBox(width:8),const Expanded(child:Text('الشاشة الأصلية • اختر عناصرها مباشرة',maxLines:2)),","Icon(Icons.dashboard_customize,color:sectionColor),const SizedBox(width:8),const Expanded(child:Text('الشاشة الأصلية • اختر عناصرها مباشرة',maxLines:2)),IconButton(tooltip:'إضافة وإدارة عناصر القسم',onPressed:addCustomControls,icon:const Icon(Icons.add_box_outlined)),")
canvas_patch('lib/native_preview/native_section.dart',"import '../native_actions.dart';","import '../native_actions.dart';\nimport '../native_custom_controls.dart';")
canvas_patch('lib/native_preview/native_section.dart',"this.onDesignPanel,this.liveElements});","this.onDesignPanel,this.liveElements,this.liveCustomControls});")
canvas_patch('lib/native_preview/native_section.dart',"  final Map<String,dynamic> Function()? liveElements;","  final Map<String,dynamic> Function()? liveElements;\n  final List<Map<String,dynamic>> Function(String)? liveCustomControls;")
canvas_patch('lib/native_preview/native_section.dart',"  void openRoute(String id){","""  Future<void> runCustomControl(Map<String,dynamic> row)async{
    final steps=NativeActionSequence.read(row['actions'],NativeActions.targets),target=steps.last['target'] as String;
    final (scope,_)=NativeActions.parse(target);
    if(!NativeActions.enabled(target,settingsFor(scope)))return;
    await NativeActionSequence.run(steps,active:()=>mounted&&NativeActions.enabled(target,settingsFor(scope)),original:null,navigate:openRoute,
      confirm:(text)async=>(await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('تأكيد'),content:Text(text),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('متابعة'))])))==true,
      message:(text)async{await showDialog<void>(context:context,builder:(c)=>AlertDialog(title:const Text('رسالة'),content:Text(text),actions:[FilledButton(onPressed:()=>Navigator.pop(c),child:const Text('متابعة'))]));});
  }
  Widget customToolbar(){
    final rows=(widget.liveCustomControls?.call(widget.scope)??NativeCustomControls.forScope(widget.settings[NativeCustomControls.key],widget.scope)).where((r)=>r['visible']==true&&NativeCustomControls.onScreen(r,widget.scope,widget.toolId)).toList();
    if(rows.isEmpty)return const SizedBox.shrink();
    return SizedBox(height:rows.any(NativeCustomControls.isPanel)?88:56,child:ListView.separated(scrollDirection:Axis.horizontal,padding:const EdgeInsets.symmetric(horizontal:8,vertical:6),itemCount:rows.length,separatorBuilder:(_,__)=>const SizedBox(width:6),itemBuilder:(c,i){
      final r=rows[i],target=(r['actions'] as List).last['target'] as String;
      final (scope,_)=NativeActions.parse(target);
      return NativeElement(id:NativeCustomControls.elementId(widget.scope,r['id'] as String),title:r['label'] as String,child:NativeCustomControls.button(r,NativeActions.enabled(target,settingsFor(scope))?()=>runCustomControl(r):null));
    }));
  }
  void openRoute(String id){""")
canvas_patch('lib/native_preview/native_section.dart',"Expanded(child:FutureBuilder<Widget>(future:content,","customToolbar(),Expanded(child:FutureBuilder<Widget>(future:content,")
(root/'test/native_custom_controls_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import '../lib/native_custom_controls.dart';
import '../lib/appearance_design.dart';

void main(){
 test('custom native button clone retains ordered actions but has distinct identity',(){
   final r=<String,dynamic>{'id':'custom_1','label':'البحث','color':'#176B59','icon':'book','visible':true,'actions':[{'type':'confirm','text':'متابعة؟'},{'type':'route','target':'khattati/search'}]};
   final copy=NativeCustomControls.duplicate(r,'custom_2');
   expect(NativeCustomControls.read([r,copy]).length,2);
   expect(copy['actions'],r['actions']);
   copy['actions'][0]['text']='رسالة أخرى';
   expect(r['actions'][0]['text'],'متابعة؟');
   expect(()=>NativeCustomControls.read([r,r]),throwsFormatException);
   expect(()=>NativeCustomControls.read([{...r,'actions':[{'type':'route','target':'missing'}]}]),throwsFormatException);
   final public=AppearanceDesign.publicDocument({'sections':{'khattati':{NativeCustomControls.key:[r]}}});
   expect(public['sections']['khattati'].containsKey(NativeCustomControls.key),false);
 });
}
""",encoding='utf-8')
print('Studio: actual locally added custom native-route buttons, clone with style/action sequence, ordering and validation integrated.')


# Individual record recovery from existing verified encrypted backup files.
# No new plaintext journal, no publication of records, no silent replacement.
canvas_patch('lib/local_backup_history.dart',"import 'manager_backup.dart';","import 'manager_backup.dart';\nimport 'advanced_forms_model.dart';")
canvas_patch('lib/local_backup_history.dart',"  static Future<void> stage(SharedPreferencesAsync prefs,String name)","""  static Future<Map<String,dynamic>> formsSnapshot(String name) => _serial(()async{
    final file=await _file(name);
    final raw=utf8.decode(await BackupCipher.decrypt(await file.readAsBytes(),await _password(create:false)));
    final values=ManagerBackup.decode(raw);
    final forms=values[AdvancedForms.key];
    return forms is String?AdvancedForms.decode(forms):AdvancedForms.empty();
  });

  static Future<void> stage(SharedPreferencesAsync prefs,String name)""")
(root/'lib/form_record_recovery.dart').write_text("""import 'dart:convert';
import 'package:flutter/material.dart';
import 'advanced_forms_model.dart';
import 'local_backup_history.dart';

class FormRecordRecovery{
  static List<Map<String,dynamic>> compare(Map current,Map historical){
    final old=AdvancedForms.maps(historical['rows']),live=AdvancedForms.maps(current['rows']);
    final byId={for(final r in live)r['id']:r};
    return [for(final row in old)if(jsonEncode(byId[row['id']]?['values'])!=jsonEncode(row['values']))
      {'id':row['id'],'kind':byId.containsKey(row['id'])?'changed':'deleted','old':row,'current':byId[row['id']]}];
  }
  static Map<String,dynamic> restore(Map input,Map historical,String pageId,String rowId){
    final next=AdvancedForms.copy(input);
    final pages=AdvancedForms.maps(next['pages']),oldPages=AdvancedForms.maps(historical['pages']);
    final p=pages.firstWhere((p)=>p['id']==pageId,orElse:()=>throw const FormatException('الشاشة الحالية غير موجودة'));
    final old=oldPages.firstWhere((p)=>p['id']==pageId,orElse:()=>throw const FormatException('الشاشة غير موجودة في النسخة'));
    final before=AdvancedForms.maps(old['rows']).firstWhere((r)=>r['id']==rowId,orElse:()=>throw const FormatException('السجل غير موجود في النسخة'));
    final rows=AdvancedForms.maps(p['rows']),i=rows.indexWhere((r)=>r['id']==rowId);
    final previous=before['values'] as Map;
    final values=<String,dynamic>{if(i>=0)...Map<String,dynamic>.from(rows[i]['values'] as Map),...Map<String,dynamic>.from(previous)};
    // Fields created after this backup remain intact. Fields whose values
    // were absent at the saved point are restored to absent, not guessed.
    for(final f in AdvancedForms.maps(old['fields'])){
      final id=f['id'] as String;if(!previous.containsKey(id))values.remove(id);
    }
    // Validate the current schema, never replace the schema from the past.
    AdvancedForms.validateRow(p,values);
    final row=<String,dynamic>{'id':rowId,'values':values};
    if(i<0){if(rows.length>=AdvancedForms.maxRows)throw const FormatException('بلغ الجدول الحد الأقصى للسجلات');rows.add(row);}else{rows[i]=row;}
    AdvancedForms.encode(next);
    return AdvancedForms.hasAutomaticRelations(next)?AdvancedForms.recalculateRelations(next):next;
  }
}

class FormRecoveryPage extends StatefulWidget{
  const FormRecoveryPage({super.key,required this.document,required this.pageId});
  final Map<String,dynamic> document;
  final String pageId;
  @override State<FormRecoveryPage> createState()=>_FormRecoveryPageState();
}
class _FormRecoveryPageState extends State<FormRecoveryPage>{
  late final Future<List<String>> backups=LocalBackupHistory.list();
  Map<String,dynamic>? old;
  String? selected;
  String error='';
  bool busy=false;
  Map<String,dynamic> get current=>AdvancedForms.maps(widget.document['pages']).firstWhere((p)=>p['id']==widget.pageId);
  Map<String,dynamic>? get past=>old==null?null:AdvancedForms.maps(old!['pages']).where((p)=>p['id']==widget.pageId).firstOrNull;
  Future<void> open(String name)async{
    if(busy)return;
    setState((){busy=true;selected=name;old=null;error='';});
    try{
      final data=await LocalBackupHistory.formsSnapshot(name);
      if(mounted)setState(()=>old=data);
    }catch(e){if(mounted)setState(()=>error=e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
  }
  String label(String name){
    final match=RegExp(r'^manager-([0-9]{13})-').firstMatch(name);
    if(match==null)return name;
    return DateTime.fromMillisecondsSinceEpoch(int.parse(match.group(1)!)).toLocal().toString().substring(0,16);
  }
  Future<void> restore(String row)async{
    if(old==null||busy)return;
    try{
      final next=FormRecordRecovery.restore(widget.document,old!,widget.pageId,row);
      final ok=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('استعادة هذا السجل؟'),content:const Text('تُستعاد قيم السجل وفق المخطط الحالي، وتبقى بقية السجلات كما هي. ستنشأ نسخة مشفرة قبل اعتماد الاستعادة. قد تعاد حسابات الحقول المرتبطة.'),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('استعادة'))]));
      if(ok==true&&mounted)Navigator.pop(context,next);
    }catch(e){if(mounted)setState(()=>error=e.toString());}
  }
  @override Widget build(BuildContext context){
    final before=past;
    final changes=before==null?<Map<String,dynamic>>[]:FormRecordRecovery.compare(current,before);
    return Scaffold(appBar:AppBar(title:const Text('سجل النسخ واستعادة السجل')),body:ListView(padding:const EdgeInsets.all(12),children:[
      const Text('استرجاع انتقائي من النسخ المحلية المشفرة، دون حذف البيانات الحالية أو إرسالها إلى الإنترنت. تعرض المقارنة حالة السجل وعدد الحقول المتغيرة دون كشف القيم المخفية.'),
      FutureBuilder<List<String>>(future:backups,builder:(c,s){
        if(s.hasError)return Text(s.error.toString());
        if(!s.hasData)return const LinearProgressIndicator();
        if(s.data!.isEmpty)return const Text('لا توجد نسخ محلية بعد.');
        return DropdownButtonFormField<String>(initialValue:selected,isExpanded:true,decoration:const InputDecoration(labelText:'تاريخ النسخة المشفرة'),items:[for(final n in s.data!)DropdownMenuItem(value:n,child:Text(label(n)))],onChanged:busy?null:(v){if(v!=null)open(v);});
      }),
      if(busy)const LinearProgressIndicator(),
      if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
      if(old!=null&&before==null)const Text('هذه الشاشة غير موجودة في النسخة المختارة.'),
      if(before!=null)...[
        Text('${changes.length} سجل محذوف أو تغير مقارنةً بالنسخة'),
        for(final change in changes.take(100))Card(child:ListTile(
          leading:Icon(change['kind']=='deleted'?Icons.restore_from_trash:Icons.history),
          title:Text('سجل '+change['id'].toString()),
          subtitle:Text(change['kind']=='deleted'?'غير موجود في البيانات الحالية':'تغيرت القيم'),
          trailing:TextButton(onPressed:()=>restore(change['id'] as String),child:const Text('استعادة')))),
        if(changes.length>100)const Text('يعرض أول ١٠٠ سجل متغير فقط؛ استخدم نسخة أحدث أو استعد السجلات على دفعات.'),
      ],
    ]));
  }
}
""",encoding='utf-8')
canvas_patch('lib/advanced_forms_page.dart',"import 'local_backup_history.dart';","import 'local_backup_history.dart';\nimport 'form_record_recovery.dart';")
canvas_patch('lib/advanced_forms_page.dart',"if(backup||automatic)await LocalBackupHistory.create(prefs);","if(backup||automatic||jsonEncode(doc)!=jsonEncode(next))await LocalBackupHistory.create(prefs);")
canvas_patch('lib/advanced_forms_page.dart',"  Future<void> attachment(Map value)async{","""  Future<void> recoverRecord()async{
    final p=page;if(p==null||busy||failed)return;
    final baseline=jsonEncode(doc);
    final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>FormRecoveryPage(document:AdvancedForms.copy(doc),pageId:p['id'] as String)));
    if(next==null||!mounted)return;
    if(jsonEncode(doc)!=baseline){notice('تغيرت مساحة العمل؛ أعد فتح الاستعادة');return;}
    await save(next,backup:true);
  }
  Future<void> attachment(Map value)async{""")
canvas_patch('lib/advanced_forms_page.dart',"label:const Text('استعلام وتعديل جماعي'))]),","label:const Text('استعلام وتعديل جماعي')),OutlinedButton.icon(onPressed:busy?null:recoverRecord,icon:const Icon(Icons.history),label:const Text('سجل النسخ واستعادة سجل'))]),")
(root/'test/form_record_recovery_test.dart').write_text("""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import '../lib/advanced_forms_model.dart';
import '../lib/form_record_recovery.dart';

Map<String,dynamic> page()=>{...AdvancedForms.page('جدول'),'id':'page_one',
 'fields':[{'id':'student_key','label':'معرف','type':'text','required':true,'hidden':false},{'id':'raw_grade','label':'درجة','type':'number','required':true,'hidden':false}],
 'rows':[{'id':'row_one','values':{'student_key':'أ','raw_grade':80}},{'id':'row_two','values':{'student_key':'ب','raw_grade':90}}]};
void main(){
 test('recover one changed or deleted record without replacing other rows or newer fields',(){
   final p=page(),old={'schema':1,'pages':[p]},current=AdvancedForms.copy(old);
   final c=current['pages'][0] as Map;
   c['fields'].add({'id':'new_note','label':'ملاحظة','type':'text','required':false,'hidden':false});
   c['rows'][0]['values'].addAll({'raw_grade':60,'new_note':'حديث'});
   c['rows'][1]['values']['raw_grade']=95;
   expect(FormRecordRecovery.compare(c,p).length,2);
   final result=FormRecordRecovery.restore(current,old,'page_one','row_one');
   expect(result['pages'][0]['rows'][0]['values']['raw_grade'],80);
   expect(result['pages'][0]['rows'][0]['values']['new_note'],'حديث');
   expect(result['pages'][0]['rows'][1]['values']['raw_grade'],95);
   expect(c['rows'][0]['values']['raw_grade'],60);
   c['rows'].removeAt(0);
   final added=FormRecordRecovery.restore(current,old,'page_one','row_one');
   expect(added['pages'][0]['rows'].length,2);
 });
 test('incompatible current validation rejects restoration without changing current data',(){
   final p=page(),old={'schema':1,'pages':[p]},current=AdvancedForms.copy(old);
   current['pages'][0]['fields'][1]['min']=85;
   final before=jsonEncode(current);
   expect(()=>FormRecordRecovery.restore(current,old,'page_one','row_one'),throwsFormatException);
   expect(jsonEncode(current),before);
 });
}
""",encoding='utf-8')
print('Studio: encrypted pre-change history and individual row restoration with current-schema and dependency validation integrated.')


# Sajli's actual student record and attendance engine consume a typed
# owner-managed schema. Keep old values when fields are hidden. All
# experimental student data remain in the isolated in-memory module.
(root/'preview_modules/sajli/lib/student_policy.dart').write_text("""import 'dart:convert';
class StudentPolicy{
  static const types={'text':'نص','number':'رقم','check':'نعم / لا','choice':'اختيار'};
  static const categories={'present':'حاضر','absent':'غائب','excused':'بعذر','late':'متأخر'};
  static List<Map<String,dynamic>> rows(Object? v)=>(v as List? ?? []).cast<Map<String,dynamic>>();
  static Map<String,dynamic> read(Object? raw){
    if(raw==null)return {'fields':<dynamic>[],'attendance':<dynamic>[]};
    if(raw is! Map||raw.keys.any((k)=>!['fields','attendance'].contains(k)))throw const FormatException('تعريف سجلي غير صالح');
    final m=Map<String,dynamic>.from(jsonDecode(jsonEncode(raw)) as Map);
    m.putIfAbsent('fields',()=> <dynamic>[]);m.putIfAbsent('attendance',()=> <dynamic>[]);
    for(final k in ['fields','attendance']){
      if(m[k] is! List||(m[k] as List).length>(k=='fields'?24:12))throw const FormatException('عدد التعريفات يتجاوز الحد');
      final ids=<String>{},labels=<String>{};
      for(final row in rows(m[k])){
        final id=row['id'],label=row['label'];
        if(id is! String||!RegExp(k=='fields'?r'^field_[a-z0-9_]{1,40}$':r'^state_[a-z0-9_]{1,40}$').hasMatch(id)||!ids.add(id)||label is! String||label.trim().isEmpty||label.length>60||!labels.add(label.trim()))throw const FormatException('معرف أو اسم مكرر أو غير صالح');
        if(k=='fields'){
          if(row.keys.any((v)=>!const {'id','label','type','required','hidden','report','options'}.contains(v))||!types.containsKey(row['type'])||['required','hidden','report'].any((v)=>row[v] is! bool))throw const FormatException('حقل تلميذ غير صالح');
          if(row['type']=='choice'){
            final options=row['options'];
            if(options is! List||options.isEmpty||options.length>40||options.any((v)=>v is! String||v.trim().isEmpty||v.length>60)||options.toSet().length!=options.length)throw const FormatException('خيارات الحقل غير صالحة');
          }
        }else if(row.length!=4||!const {'id','label','category','active'}.containsAll(row.keys)||!categories.containsKey(row['category'])||row['active'] is! bool||categories.containsValue(label.trim())){throw const FormatException('حالة حضور غير صالحة');}
      }
    }
    return m;
  }
  static Map<String,dynamic> values(Map student)=>Map<String,dynamic>.from(jsonDecode(jsonEncode(student['customData']??{})) as Map);
  static void validate(Map policy,Map values){
    for(final f in rows(policy['fields'])){
      if(f['hidden']==true)continue;
      final v=values[f['id']];
      if(v==null||v is String&&v.trim().isEmpty){
        if(f['required']==true)throw FormatException('${f['label']} مطلوب');
        continue;
      }
      final ok=switch(f['type']){'text'=>v is String&&v.length<=500,'number'=>v is num&&v.isFinite&&v.abs()<=1e12,'check'=>v is bool,'choice'=>v is String&&(f['options'] as List).contains(v),_=>false};
      if(!ok)throw FormatException('قيمة غير صالحة: ${f['label']}');
    }
  }
  static String display(Object? v)=>v==null?'—':v is bool?(v?'نعم':'لا'):v.toString();
}
""".replace('$','$'),encoding='utf-8')
(root/'lib/student_policy_editor.dart').write_text("""import 'package:flutter/material.dart';
import 'package:sajli/student_policy.dart';

class StudentPolicyEditor extends StatefulWidget{
  const StudentPolicyEditor({super.key,required this.initial});
  final Object? initial;
  @override State<StudentPolicyEditor> createState()=>_StudentPolicyEditorState();
}
class _StudentPolicyEditorState extends State<StudentPolicyEditor>{
  late final draft=StudentPolicy.read(widget.initial);
  String error='';
  List<Map<String,dynamic>> list(String kind)=>StudentPolicy.rows(draft[kind]);
  String nextId(String kind){for(var i=1;;i++){final id=(kind=='fields'?'field_':'state_')+i.toString();if(!list(kind).any((r)=>r['id']==id))return id;}}
  Future<void> edit(String kind,[Map<String,dynamic>? original])async{
    final field=kind=='fields';
    final value=original==null?<String,dynamic>{'id':nextId(kind),'label':'',if(field)...{'type':'text','required':false,'hidden':false,'report':false}else...{'category':'excused','active':true}}:Map<String,dynamic>.of(original);
    String options=(value['options'] as List? ?? []).join('\\n');
    final result=await showDialog<Map<String,dynamic>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,refresh)=>AlertDialog(title:Text(field?'خصائص حقل التلميذ':'تعريف حالة حضور'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
      TextFormField(initialValue:value['label'] as String,maxLength:60,decoration:const InputDecoration(labelText:'الاسم'),onChanged:(v)=>value['label']=v.trim()),
      if(field)...[
        if(original==null)DropdownButtonFormField<String>(initialValue:value['type'] as String,decoration:const InputDecoration(labelText:'نوع البيانات'),items:[for(final e in StudentPolicy.types.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v){if(v!=null)refresh(()=>value['type']=v);})else Text('النوع ثابت لحماية البيانات: '+StudentPolicy.types[value['type']]!),
        if(value['type']=='choice')TextFormField(initialValue:options,maxLines:4,decoration:const InputDecoration(labelText:'الخيارات، كل خيار في سطر'),onChanged:(v)=>options=v),
        SwitchListTile(title:const Text('إلزامي عند حفظ التلميذ'),value:value['required']==true,onChanged:(v)=>refresh(()=>value['required']=v)),
        SwitchListTile(title:const Text('إخفاء دون حذف البيانات'),value:value['hidden']==true,onChanged:(v)=>refresh(()=>value['hidden']=v)),
        SwitchListTile(title:const Text('السماح بإدراجه في تقرير التلميذ'),subtitle:const Text('متوقف افتراضياً للخصوصية'),value:value['report']==true,onChanged:(v)=>refresh(()=>value['report']=v)),
      ]else...[
        if(original==null)DropdownButtonFormField<String>(initialValue:value['category'] as String,decoration:const InputDecoration(labelText:'احتسابها ضمن الإحصائيات'),items:[for(final e in StudentPolicy.categories.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v){if(v!=null)refresh(()=>value['category']=v);})else Text('التصنيف ثابت حتى لا تتغير الإحصائيات السابقة: '+StudentPolicy.categories[value['category']]!),
        SwitchListTile(title:const Text('إتاحتها للتسجيل الجديد'),value:value['active']==true,onChanged:(v)=>refresh(()=>value['active']=v)),
      ],
    ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:(){if(field&&value['type']=='choice')value['options']=options.split('\\n').map((v)=>v.trim()).where((v)=>v.isNotEmpty).toList();else{value.remove('options');}Navigator.pop(ctx,value);},child:const Text('اعتماد'))])));
    if(result==null||!mounted)return;
    try{
      final current=list(kind);
      final next=[...current];if(original==null){next.add(result);}else{next[current.indexOf(original)]=result;}
      final checked=StudentPolicy.read({...draft,kind:next});
      setState((){draft[kind]=checked[kind];error='';});
    }catch(e){setState(()=>error=e.toString());}
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('حقول سجلي وحالات الحضور')),body:ListView(padding:const EdgeInsets.all(12),children:[
    const Text('تُضاف الحقول إلى نموذج التلميذ الأصلي. الإخفاء يحفظ البيانات القديمة. حالات الحضور المخصصة تدخل في الإحصائيات تحت التصنيف المحدد.'),
    for(final kind in ['fields','attendance'])Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(children:[
      ListTile(leading:CircleAvatar(backgroundColor:kind=='fields'?const Color(0xff356bd3):const Color(0xff168d73),child:Icon(kind=='fields'?Icons.badge_outlined:Icons.fact_check_outlined,color:Colors.white)),title:Text(kind=='fields'?'حقول التلميذ':'حالات الحضور')),
      ReorderableListView.builder(shrinkWrap:true,physics:const NeverScrollableScrollPhysics(),itemCount:list(kind).length,onReorder:(a,b)=>setState((){if(b>a)b--;final rows=list(kind);rows.insert(b,rows.removeAt(a));}),itemBuilder:(c,i){final r=list(kind)[i];return ListTile(key:ValueKey(r['id']),title:Text(r['label'] as String),subtitle:Text(kind=='fields'?(StudentPolicy.types[r['type']]!+(r['hidden']==true?' • مخفي':'')):(StudentPolicy.categories[r['category']]!+(r['active']==true?'':' • معطل للتسجيل الجديد'))),onTap:()=>edit(kind,r));}),
      OutlinedButton.icon(onPressed:list(kind).length>=(kind=='fields'?24:12)?null:()=>edit(kind),icon:const Icon(Icons.add),label:Text(kind=='fields'?'إضافة حقل':'إضافة حالة')),
    ]))),
    if(error.isNotEmpty)Text(error,style:TextStyle(color:Theme.of(context).colorScheme.error)),
  ]),bottomNavigationBar:SafeArea(child:Padding(padding:const EdgeInsets.all(12),child:FilledButton.icon(onPressed:()=>Navigator.pop(context,StudentPolicy.read(draft)),icon:const Icon(Icons.save),label:const Text('حفظ تعريفات سجلي')))));
}
""",encoding='utf-8')
canvas_patch('lib/local_functional.dart',"import 'native_preview/bell/domain.dart' as bell;","import 'native_preview/bell/domain.dart' as bell;\nimport 'package:sajli/student_policy.dart';")
canvas_patch('lib/local_functional.dart',"keys(recordDefaults.keys);for(final k","keys([...recordDefaults.keys,'studentPolicy']);if(map.containsKey('studentPolicy'))map['studentPolicy']=StudentPolicy.read(map['studentPolicy']);for(final k")
canvas_patch('lib/local_functional.dart',"data['calc']=weights;for(final k in ['rounding','missingMonthly'","data['calc']=weights;if(policy.containsKey('studentPolicy'))data['studentPolicy']=StudentPolicy.read(policy['studentPolicy']);for(final k in ['rounding','missingMonthly'")
canvas_patch('lib/functional_workbench.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'student_policy_editor.dart';")
canvas_patch('lib/functional_workbench.dart',"  Future<void> parameters()async{","""  Future<void> studentPolicy()async{
    final local=LocalFunctional.read('records',draft[LocalFunctional.key]);
    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>StudentPolicyEditor(initial:local['studentPolicy'])));
    if(result!=null&&mounted)setLocal({...local,'studentPolicy':result});
  }
  Future<void> parameters()async{""")
canvas_patch('lib/functional_workbench.dart',"      if(scope=='records')entry(Icons.calculate,","      if(scope=='records')entry(Icons.badge_outlined,'حقول التلميذ وحالات الحضور','إضافة حقول أصلية وتحديد تصنيف حالات الحضور والتقارير',studentPolicy),\n      if(scope=='records')entry(Icons.calculate,")
p=root/'lib/functional_workbench.dart'
s=p.read_text(encoding='utf-8')
s=s.replace("if(scope=='records')const Text('تحرير مخطط الحقول الأصلية والتحقق المخصص غير مدعوم بعد. قواعد احتساب الدرجات المحلية أدناه مرتبطة بالمحرك.'),","if(scope=='records')const Text('حقول التلميذ وحالات الحضور وقواعد الدرجات مرتبطة بالمصدر المحلي المضمّن، ولا تغير سجلات المدرسة الحقيقية.'),")
p.write_text(s,encoding='utf-8')
canvas_patch('preview_modules/sajli/lib/records.dart',"import 'dart:convert';","import 'dart:convert';\nimport 'student_policy.dart';")
canvas_patch('preview_modules/sajli/lib/records.dart',"  final Json data;","""  final Json data;
  Map<String,dynamic> get studentPolicy=>StudentPolicy.read(data['studentPolicy']);
  List<Json> get studentFields=>StudentPolicy.rows(studentPolicy['fields']).where((f)=>f['hidden']!=true).toList();
  Map<String,String> get attendanceOptions=>{...attendanceLabels,for(final r in StudentPolicy.rows(studentPolicy['attendance']))r['id'] as String:r['label'] as String};
  Map<String,String> attendanceChoices(Object? selected)=>{...attendanceLabels,for(final r in StudentPolicy.rows(studentPolicy['attendance']))if(r['active']==true||r['id']==selected)r['id'] as String:r['label'] as String,if(selected is String&&selected.isNotEmpty&&!attendanceOptions.containsKey(selected))selected:'حالة سابقة'};
  String attendanceCategory(Object? status){
    if(attendanceLabels.containsKey(status))return status as String;
    final row=StudentPolicy.rows(studentPolicy['attendance']).where((r)=>r['id']==status).firstOrNull;
    return row?['category'] as String? ?? '';
  }
  Map<String,int> attendanceDetailedSummary(String id,String month){
    final counts=<String,int>{for(final k in attendanceOptions.keys)k:0};
    for(final e in object(data['attendance']).entries){
      if(!e.key.startsWith('$month-'))continue;
      final code=object(e.value)[id]?.toString();
      if(code!=null&&counts.containsKey(code))counts[code]=counts[code]!+1;
    }
    return counts;
  }""")
canvas_patch('preview_modules/sajli/lib/records.dart',"      final status = object(entry.value)[id]?.toString();\n      if (result.containsKey(status)) result[status!] = result[status]! + 1;","      final status = attendanceCategory(object(entry.value)[id]);\n      if (result.containsKey(status)) result[status] = result[status]! + 1;")
# Extend the existing native edit dialog, preserving every original field.
canvas_patch('preview_modules/sajli/lib/main.dart',"import 'records.dart';","import 'records.dart';\nimport 'student_policy.dart';")
canvas_patch('preview_modules/sajli/lib/main.dart',"    var notes = student?['notes']?.toString() ?? '';","    var notes = student?['notes']?.toString() ?? '';\n    final extra=StudentPolicy.values(student??{});\n    String validation='';")
p=root/'preview_modules/sajli/lib/main.dart'
s=p.read_text(encoding='utf-8')
start=s.index('  Future<void> editStudent(')
end=s.index('  Future<void> editCourse(',start)
part=s[start:end]
anchor="decoration: const InputDecoration(labelText: 'ملاحظات'),"
i=part.index(anchor)
# Find the trailing comma on the wrapper constructor line after decoration.
i=part.index('\n',i)
j=part.index('\n',i+1)
# Actual original TextFormField may have a NativeElement wrapper; preserve
# all closing parentheses and add the new widgets at the children boundary.
boundary=part.index('                  ],',j)
part=part[:boundary]+"""                    if(records.studentFields.isNotEmpty)const Divider(),
                    for(final f in records.studentFields)Builder(builder:(c){
                      final key=f['id'] as String,label=f['label'] as String;
                      final v=extra[key];
                      if(f['type']=='check')return SwitchListTile(title:Text(label),value:v==true,onChanged:(v)=>setDialog(()=>extra[key]=v));
                      if(f['type']=='choice'){
                        final options=(f['options'] as List).cast<String>();
                        return DropdownButtonFormField<String>(initialValue:options.contains(v)?v as String:null,decoration:InputDecoration(labelText:label),isExpanded:true,items:[for(final choice in options)DropdownMenuItem(value:choice,child:Text(choice))],onChanged:(v)=>setDialog(()=>extra[key]=v));
                      }
                      return TextFormField(key:ValueKey(key),initialValue:v?.toString()??'',maxLength:500,keyboardType:f['type']=='number'?const TextInputType.numberWithOptions(decimal:true,signed:true):TextInputType.text,decoration:InputDecoration(labelText:label+(f['required']==true?' *':'')),onChanged:(v)=>extra[key]=f['type']=='number'?(v.trim().isEmpty?null:num.tryParse(asciiDigits(v))??v):v);
                    }),
                    if(validation.isNotEmpty)Text(validation,style:TextStyle(color:Theme.of(context).colorScheme.error)),
"""+part[boundary:]
before="""onPressed: () => Navigator.pop(dialog, (
                    name: typed.trim(),
                    gender: gender,
                    number: number.trim(),
                    notes: notes.trim(),
                    archive: false,
                  )),"""
after="""onPressed: () {
                    try{
                      StudentPolicy.validate(records.studentPolicy,extra);
                      Navigator.pop(dialog,(
                        name:typed.trim(),gender:gender,number:number.trim(),notes:notes.trim(),archive:false,
                      ));
                    }catch(e){setDialog(()=>validation=e.toString());}
                  },"""
assert part.count(before)==1,'Sajli custom save anchor'
part=part.replace(before,after,1)
part=part.replace("'number': value.number.isEmpty ? 'ST-$newId' : value.number,","'number': value.number.isEmpty ? 'ST-$newId' : value.number,\n          if(extra.isNotEmpty)'customData':extra,")
part=part.replace("'number': value.number,\n          });","'number': value.number,\n            if(extra.isNotEmpty)'customData':extra,\n          });")
s=s[:start]+part+s[end:]
# Dynamic attendance state selections and aggregates in actual native UI.
s=s.replace("attendanceLabels[status]","records.attendanceOptions[status]")
s=s.replace("final status=statuses[id(pupil)]?.toString()??'';","final status=records.attendanceCategory(statuses[id(pupil)]);")
s=s.replace("...attendanceLabels}.entries","...records.attendanceChoices(draft[id(s)])}.entries")
s=s.replace("statuses[id(s)] == 'present'","records.attendanceCategory(statuses[id(s)]) == 'present'")
s=s.replace("['absent', 'excused'].contains(statuses[id(s)])","['absent', 'excused'].contains(records.attendanceCategory(statuses[id(s)]))")
s=s.replace("!attendanceLabels.containsKey(statuses[id(s)])","!records.attendanceOptions.containsKey(statuses[id(s)])")
s=s.replace("...attendanceLabels.entries,","...records.attendanceChoices(statuses[id(s)]).entries,")
p.write_text(s,encoding='utf-8')
canvas_patch('preview_modules/sajli/lib/student_sheet.dart',"import 'records.dart';","import 'records.dart';\nimport 'student_policy.dart';")
canvas_patch('preview_modules/sajli/lib/student_sheet.dart',"value:attendanceLabels.containsKey(widget.records.attendance(date)[_studentId])","value:widget.records.attendanceChoices(widget.records.attendance(date)[_studentId]).containsKey(widget.records.attendance(date)[_studentId])")
canvas_patch('preview_modules/sajli/lib/student_sheet.dart',"for(final entry in attendanceLabels.entries)","for(final entry in widget.records.attendanceChoices(widget.records.attendance(date)[_studentId]).entries)")
canvas_patch('preview_modules/sajli/lib/student_sheet.dart',"  List<Widget> _notes(BuildContext context) => [","""  List<Widget> _notes(BuildContext context) => [
    if(widget.records.studentFields.isNotEmpty)...[
      Text('البيانات الإضافية',style:Theme.of(context).textTheme.titleMedium),
      for(final f in widget.records.studentFields)ListTile(title:Text(f['label'] as String),subtitle:Text(StudentPolicy.display(StudentPolicy.values(widget.student)[f['id']]))),
    ],""")
canvas_patch('preview_modules/sajli/lib/report_data.dart',"import 'records.dart';","import 'records.dart';\nimport 'student_policy.dart';")
p=root/'preview_modules/sajli/lib/report_data.dart'
s=p.read_text(encoding='utf-8')
s=s.replace('...attendanceLabels.values','...records.attendanceOptions.values').replace('...attendanceLabels.keys.map','...records.attendanceOptions.keys.map').replace('attendanceLabels.values.toList()','records.attendanceOptions.values.toList()').replace('[attendanceLabels.keys.map','[records.attendanceOptions.keys.map').replace('records.attendanceSummary(id(s), monthKey)','records.attendanceDetailedSummary(id(s), monthKey)').replace('records.attendanceSummary(studentId, monthKey)','records.attendanceDetailedSummary(studentId, monthKey)')
p.write_text(s,encoding='utf-8')
canvas_patch('preview_modules/sajli/lib/report_data.dart',"      if (kind == ReportKind.student || fields.contains(ParentField.grades)) {","""      if(kind==ReportKind.student){
        final fields=records.studentFields.where((f)=>f['report']==true).toList();
        final values=StudentPolicy.values(student);
        if(fields.isNotEmpty)sections.add(ReportSection('البيانات الإضافية',['الحقل','القيمة'],[for(final f in fields)[f['label'] as String,StudentPolicy.display(values[f['id']])]]));
      }
      if (kind == ReportKind.student || fields.contains(ParentField.grades)) {""")
(root/'test/sajli_student_policy_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:sajli/student_policy.dart';
import 'package:sajli/records.dart';
import '../lib/local_functional.dart';

void main(){
 test('native custom attendance states contribute to aggregate and detailed summaries',(){
   final data=<String,dynamic>{'attendance':<String,dynamic>{}};
   final policy={'fields':<dynamic>[],'attendance':[{'id':'state_medical','label':'إجازة طبية','category':'excused','active':true}]};
   LocalFunctional.applyRecords(data,{'studentPolicy':policy});
   final r=Records(data);
   r.setAttendance('2026-12-06','one','state_medical');
   r.setAttendance('2026-12-07','one','excused');
   expect(r.attendanceSummary('one','2026-12')['excused'],2);
   expect(r.attendanceDetailedSummary('one','2026-12')['state_medical'],1);
   expect(r.attendanceDetailedSummary('one','2026-12')['excused'],1);
   expect(r.attendanceChoices(null)['state_medical'],'إجازة طبية');
   data['studentPolicy']['attendance'][0]['active']=false;
   expect(r.attendanceChoices(null).containsKey('state_medical'),false);
   expect(r.attendanceChoices('state_medical')['state_medical'],'إجازة طبية');
   expect(r.attendanceSummary('one','2026-12')['excused'],2);
 });
 test('custom student fields validate required typed values and hiding retains historical data',(){
   final p=StudentPolicy.read({'fields':[{'id':'field_bus','label':'رقم الحافلة','type':'number','required':true,'hidden':false,'report':false}]});
   expect(()=>StudentPolicy.validate(p,{}),throwsFormatException);
   final values={'field_bus':12};StudentPolicy.validate(p,values);
   p['fields'][0]['hidden']=true;StudentPolicy.validate(p,values);
   expect(values['field_bus'],12);
 });
}
""",encoding='utf-8')
print('Studio: actual Sajli student form fields, validation, report opt-in and custom classified attendance integrated.')


# New Qawaemi templates use the same native model, editor, roster and exporters.
canvas_patch('lib/native_preview/qawaemi/header_policy.dart',"  static List<Template> applyAll(List<Template> originals,Object? raw){", """  static List<Map<String,dynamic>> definitions(Object? raw){
    if(raw==null)return [];
    if(raw is! List||raw.length>20)fail('حد القوالب المخصصة ٢٠');
    final result=<Map<String,dynamic>>[],ids=<String>{};
    for(final value in raw){
      if(value is! Map)fail('تعريف قالب غير صالح');
      final g=value['g'],m=value['m'],cols=value['cols'],h=value['h'],rows=value['sourceRows'];
      if(g is! String||!grades.contains(g)||m is! String||m.trim().isEmpty||m.length>80||m.contains('|')||m!=norm(m.trim())||cols is! int||cols<3||cols>32||h is! int||h<1||h>8||rows is! int||rows<1||rows>200||value['nameCol']!=2)fail('بيانات قالب غير صالحة');
      final header=check({'cols':cols,'h':h,'weights':value['headerWeights'],'cells':value['cells']});
      if(!ids.add('$g|$m'))fail('قالب مكرر');
      result.add({'g':g,'m':m,'sourceG':g,'sourceM':m,'cols':cols,'h':h,'sourceRows':rows,'nameCol':2,'headerWeights':header['weights'],'cells':header['cells']});
    }
    return result;
  }
  static Map<String,dynamic> create(String grade,String subject,List<String> labels){
    final titles=['ت','رقم القيد','اسم التلميذ',...labels];
    final cols=titles.length;
    return definitions([{'g':grade,'m':norm(subject.trim()),'cols':cols,'h':1,'sourceRows':28,'nameCol':2,'headerWeights':[0.57,1.3,4.8,for(final _ in labels)1.0],'cells':[for(var i=0;i<cols;i++){'label':titles[i],'dir':'','x':i,'y':0,'span':1,'rs':1}]}]).single;
  }
  static List<Template> allTemplates(List<Template> originals,Object? additions){
    final all=[...originals,...definitions(additions).map(Template.new)];
    if(all.map((t)=>t.id).toSet().length!=all.length)fail('اسم القالب مستخدم في الصف نفسه');
    return all;
  }
  static List<Template> applyAll(List<Template> originals,Object? raw,{Object? additions}){
    originals=allTemplates(originals,additions);""")
canvas_patch('lib/local_functional.dart',"keys([...listDefaults.keys,'templateOverrides']);","keys([...listDefaults.keys,'templateOverrides','templateDefinitions']);if(map.containsKey('templateDefinitions'))map['templateDefinitions']=QawaemiHeaders.definitions(map['templateDefinitions']);")
canvas_patch('lib/local_functional.dart',"..remove('templateOverrides')).map","..remove('templateOverrides')..remove('templateDefinitions')).map")
canvas_patch('lib/native_preview/qawaemi/main.dart',"originals=QawaemiHeaders.applyAll(templates,LocalFunctional.read('lists',widget.design[LocalFunctional.key])['templateOverrides']);","final policy=LocalFunctional.read('lists',widget.design[LocalFunctional.key]);originals=QawaemiHeaders.applyAll(templates,policy['templateOverrides'],additions:policy['templateDefinitions']);")
canvas_patch('lib/functional_workbench.dart',"QawaemiHeaderEditor(initial:local['templateOverrides'])","QawaemiHeaderEditor(initial:local['templateOverrides'],definitions:local['templateDefinitions'])")
canvas_patch('lib/functional_workbench.dart',"setLocal({...local,'templateOverrides':next});","setLocal({...local,'templateOverrides':next['overrides'],'templateDefinitions':next['definitions']});")
canvas_patch('lib/qawaemi_header_editor.dart',"const QawaemiHeaderEditor({super.key,required this.initial});\n  final Object? initial;","const QawaemiHeaderEditor({super.key,required this.initial,this.definitions});\n  final Object? initial,definitions;")
canvas_patch('lib/qawaemi_header_editor.dart',"late Map<String,dynamic> overrides=QawaemiHeaders.validate(widget.initial);","late Map<String,dynamic> overrides=QawaemiHeaders.validate(widget.initial);\n  late List<Map<String,dynamic>> definitions=QawaemiHeaders.definitions(widget.definitions);")
canvas_patch('lib/qawaemi_header_editor.dart',"QawaemiHeaders.applyAll(rows,overrides);","QawaemiHeaders.applyAll(rows,overrides,additions:definitions);")
canvas_patch('lib/qawaemi_header_editor.dart',"void checkpoint(){history.add(QawaemiHeaders.copy(overrides));","Map<String,dynamic> snapshot()=>QawaemiHeaders.copy({'overrides':overrides,'definitions':definitions});\n  void checkpoint(){history.add(snapshot());")
canvas_patch('lib/qawaemi_header_editor.dart',"to.add(QawaemiHeaders.copy(overrides));overrides=from.removeLast();","to.add(snapshot());final previous=from.removeLast();overrides=QawaemiHeaders.validate(previous['overrides']);definitions=QawaemiHeaders.definitions(previous['definitions']);")
canvas_patch('lib/qawaemi_header_editor.dart',"void save(){try{Navigator.pop(context,QawaemiHeaders.validate(overrides));}catch(e){setState(()=>error=e.toString());}}","""Future<void> createTemplate(List<Template> originals)async{
    var grade=grades.first,subject='',labels='';
    final next=await showDialog<Map<String,dynamic>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,refresh)=>AlertDialog(title:const Text('إنشاء قالب قائمة من الصفر'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
      DropdownButtonFormField<String>(initialValue:grade,decoration:const InputDecoration(labelText:'الصف'),items:[for(final g in grades)DropdownMenuItem(value:g,child:Text(g))],onChanged:(v){if(v!=null)refresh(()=>grade=v);}),
      TextFormField(maxLength:80,decoration:const InputDecoration(labelText:'اسم القائمة أو المادة'),onChanged:(v)=>subject=v),
      const Text('تضاف أعمدة التسلسل والقيد والاسم تلقائياً لحماية ربط التلاميذ.'),
      TextFormField(minLines:3,maxLines:8,decoration:const InputDecoration(labelText:'عناوين الأعمدة الأخرى، كل عنوان في سطر'),onChanged:(v)=>labels=v),
    ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(ctx,{'grade':grade,'subject':subject,'labels':labels}),child:const Text('إنشاء'))])));
    if(next==null||!mounted)return;
    try{
      final cols=(next['labels'] as String).split('\\n').map((v)=>v.trim()).where((v)=>v.isNotEmpty).toList();
      final definition=QawaemiHeaders.create(next['grade'] as String,next['subject'] as String,cols);
      final all=QawaemiHeaders.definitions([...definitions,definition]);
      QawaemiHeaders.applyAll(originals,overrides,additions:all);
      setState((){checkpoint();definitions=all;selected=Template(definition).id;column=0;chosen.clear();error='';});
    }catch(e){setState(()=>error=e.toString());}
  }
  Future<void> save()async{try{QawaemiHeaders.applyAll(await source,overrides,additions:definitions);if(mounted)Navigator.pop(context,snapshot());}catch(e){if(mounted)setState(()=>error=e.toString());}}""")
canvas_patch('lib/qawaemi_header_editor.dart',"final rows=s.data!,t=rows.firstWhere","final originals=s.data!,rows=QawaemiHeaders.allTemplates(originals,definitions),t=rows.firstWhere")
canvas_patch('lib/qawaemi_header_editor.dart',"      const Text('تحرير هندسة رأس الجدول الأصلي.","      FilledButton.tonalIcon(onPressed:definitions.length>=20?null:()=>createTemplate(originals),icon:const Icon(Icons.add_box_outlined),label:const Text('إنشاء قالب قائمة من الصفر')),\n      const Text('تحرير هندسة رأس الجدول الأصلي.")
(root/'test/qawaemi_new_template_test.dart').write_text("""import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import 'package:archive/archive.dart';
import '../lib/local_functional.dart';
import '../lib/native_preview/qawaemi/model.dart';
import '../lib/native_preview/qawaemi/header_policy.dart';
import '../lib/native_preview/qawaemi/paper.dart';
import '../lib/native_preview/qawaemi/exports.dart';
void main(){
 test('new native template retains roster columns, header geometry and editable exports',(){
   final d=QawaemiHeaders.create('الأول','نشاط المدرسة',['درجة','ملاحظات']);
   final p=LocalFunctional.read('lists',{'templateDefinitions':[d]});
   final t=QawaemiHeaders.applyAll([],null,additions:p['templateDefinitions']).single;
   expect(t.cols,5);expect(t.nameCol,2);expect(t.weights.length,5);
   final v=defaults()..addAll({'grade':t.grade,'subject':t.subject,'names':'١٢ | تلميذ'});
   final pages=fittedPages(t,v,{});
   expect(pages.first.value(0,1),'١٢');expect(pages.first.value(0,2),'تلميذ');
   for(final bytes in [makeDocx(pages),makeXlsx(pages)]){
     final z=ZipDecoder().decodeBytes(bytes);
     expect(z.files.where((f)=>f.name.endsWith('.xml')).map((f)=>utf8.decode(f.content as List<int>)).join(),contains('نشاط المدرسة'));
   }
   expect(()=>QawaemiHeaders.allTemplates([t],[d]),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: new native Qawaemi templates integrated with header editor, roster mapping and export pipeline.')


# Real SQLite schema inspection and additive migration, for selected
# standalone database copies. Never access another application's sandbox.
# Existing runtime and offline migration tools share a constrained operation set.
canvas_patch('tools/ModuleMigrationBridge.kt',"            if (call.method != \"migrateCopy\")", """            if (call.method == "inspectCopy") {
                val bytes = call.argument<ByteArray>("database")
                if (bytes == null || bytes.size !in 100..(32*1024*1024)) {
                    result.error("MIGRATION","Invalid database",null); return@setMethodCallHandler
                }
                Thread {
                    val dir = File(context.cacheDir, "module-inspect-" + java.util.UUID.randomUUID())
                    try {
                        require(dir.mkdir())
                        require(bytes.copyOfRange(0,16).contentEquals("SQLite format 3\\u0000".toByteArray(Charsets.US_ASCII)))
                        val file=File(dir,"copy.db"); file.writeBytes(bytes)
                        val report=SQLiteDatabase.openDatabase(file.path,null,SQLiteDatabase.OPEN_READONLY or SQLiteDatabase.NO_LOCALIZED_COLLATORS).use { db ->
                            db.rawQuery("PRAGMA quick_check",null).use { require(it.moveToFirst() && it.getString(0)=="ok") { "Integrity check failed" } }
                            val tables=mutableListOf<Map<String,Any?>>()
                            db.rawQuery("SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*' ORDER BY name",null).use { cursor ->
                                while(cursor.moveToNext()) {
                                    require(tables.size<128) { "Too many tables" }
                                    val name=cursor.getString(0)
                                    if(!identifier.matches(name)) continue
                                    val columns=mutableListOf<Map<String,Any?>>()
                                    db.rawQuery("PRAGMA table_info("+ident(name)+")",null).use { c ->
                                        while(c.moveToNext()) {
                                            require(columns.size<256) { "Too many columns" }
                                            columns.add(mapOf("name" to c.getString(1),"type" to c.getString(2),"required" to (c.getInt(3)!=0),"pk" to c.getInt(5)))
                                        }
                                    }
                                    val count=db.rawQuery("SELECT COUNT(*) FROM "+ident(name),null).use { c -> c.moveToFirst(); c.getLong(0) }
                                    val relations=mutableListOf<Map<String,Any?>>()
                                    db.rawQuery("PRAGMA foreign_key_list("+ident(name)+")",null).use { f ->
                                        while(f.moveToNext()){
                                            require(relations.size<256) { "Too many relationships" }
                                            relations.add(mapOf("table" to f.getString(2),"from" to f.getString(3),"to" to f.getString(4),"onDelete" to f.getString(6)))
                                        }
                                    }
                                    tables.add(mapOf("name" to name,"columns" to columns,"rows" to count,"relations" to relations))
                                }
                            }
                            mapOf("version" to db.version,"tables" to tables)
                        }
                        android.os.Handler(android.os.Looper.getMainLooper()).post { result.success(report) }
                    } catch(e:Exception) {
                        android.os.Handler(android.os.Looper.getMainLooper()).post { result.error("MIGRATION",e.message,null) }
                    } finally { dir.deleteRecursively() }
                }.start()
                return@setMethodCallHandler
            }
            if (call.method != "migrateCopy")""")
canvas_patch('tools/ModuleMigrationBridge.kt','                            else -> error("Unsupported migration operation")',"""                            "createTable" -> {
                                require(step.keys==setOf("op","table")) { "Invalid table definition" }
                                "CREATE TABLE $table (id INTEGER PRIMARY KEY)"
                            }
                            "createRelatedTable" -> {
                                require(step.keys==setOf("op","table","parent","parentColumn")) { "Invalid relationship definition" }
                                val parent=ident(step["parent"])
                                val parentColumn=ident(step["parentColumn"])
                                require(step["table"]!=step["parent"]) { "Self relationship is not supported" }
                                "CREATE TABLE $table (id INTEGER PRIMARY KEY, parent_id INTEGER NOT NULL REFERENCES $parent ($parentColumn) ON DELETE RESTRICT)"
                            }
                            "createIndex" -> {
                                require(step.keys==setOf("op","table","column","index")) { "Invalid index definition" }
                                "CREATE INDEX ${ident(step["index"])} ON $table (${ident(step["column"])})"
                            }
                            else -> error("Unsupported migration operation")""")
canvas_patch('tools/ModuleMigrationBridge.kt',"                            sql.forEach { db.execSQL(it) }", """                            fun counts(): Map<String,Long> {
                                val output=mutableMapOf<String,Long>()
                                db.rawQuery("SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'",null).use { c ->
                                    while(c.moveToNext()){
                                        val name=c.getString(0)
                                        require(identifier.matches(name)) { "Unsupported table name; migration cancelled" }
                                        output[name]=db.rawQuery("SELECT COUNT(*) FROM "+ident(name),null).use { rows -> rows.moveToFirst(); rows.getLong(0) }
                                    }
                                }
                                return output
                            }
                            db.rawQuery("PRAGMA foreign_key_check",null).use { require(!it.moveToFirst()) { "Existing foreign key violation; migration cancelled" } }
                            val before=counts()
                            sql.forEachIndexed { index, statement ->
                                val step=steps[index] as Map<*,*>
                                if(step["op"]=="createRelatedTable"){
                                    val primary=mutableListOf<Pair<String,String>>()
                                    db.rawQuery("PRAGMA table_info("+ident(step["parent"])+")",null).use { c ->
                                        while(c.moveToNext())if(c.getInt(5)>0)primary.add(Pair(c.getString(1),c.getString(2)))
                                    }
                                    require(primary.size==1 && primary[0].first==step["parentColumn"] && primary[0].second.equals("INTEGER",ignoreCase=true)) { "Parent must have a single INTEGER primary key" }
                                }
                                if(step["op"]=="createIndex"){
                                    val columns=mutableSetOf<String>()
                                    db.rawQuery("PRAGMA table_info("+ident(step["table"])+")",null).use { c ->
                                        while(c.moveToNext())columns.add(c.getString(1))
                                    }
                                    require(columns.contains(step["column"])) { "Index column does not exist" }
                                }
                                db.execSQL(statement)
                            }
                            val after=counts()
                            require(before.all { (name,count) -> after[name]==count }) { "Existing table row counts changed" }
                            db.rawQuery("PRAGMA foreign_key_check",null).use { require(!it.moveToFirst()) { "Foreign key violation after migration" } }
                            db.rawQuery("PRAGMA quick_check",null).use { require(it.moveToFirst() && it.getString(0)=="ok") { "Integrity check failed after migration" } }""")
canvas_patch('tools/module_migrations.py',"        else: raise ValueError('unsupported migration operation')","""        elif s.get('op')=='createTable' and set(s)=={'op','table'}:
            ops.append(f'CREATE TABLE {ident(s["table"])} (id INTEGER PRIMARY KEY)')
        elif s.get('op')=='createRelatedTable' and set(s)=={'op','table','parent','parentColumn'}:
            if s['table']==s['parent']: raise ValueError('self relationship is not supported')
            ops.append(f'CREATE TABLE {ident(s["table"])} (id INTEGER PRIMARY KEY, parent_id INTEGER NOT NULL REFERENCES {ident(s["parent"])} ({ident(s["parentColumn"])}) ON DELETE RESTRICT)')
        elif s.get('op')=='createIndex' and set(s)=={'op','table','column','index'}:
            ops.append(f'CREATE INDEX {ident(s["index"])} ON {ident(s["table"])} ({ident(s["column"])})')
        else: raise ValueError('unsupported migration operation')""")
canvas_patch('tools/module_migrations.py',"            for sql in ops: db.execute(sql)","""            def counts():
                tables=db.execute("SELECT name FROM sqlite_master WHERE type='table' AND name NOT GLOB 'sqlite_*'").fetchall()
                return {name:db.execute('SELECT COUNT(*) FROM '+ident(name)).fetchone()[0] for (name,) in tables}
            if db.execute('PRAGMA foreign_key_check').fetchone() is not None: raise ValueError('existing foreign key violation')
            before=counts()
            for step,sql in zip(plan['steps'],ops):
                if step['op']=='createRelatedTable':
                    primary=[r for r in db.execute('PRAGMA table_info('+ident(step['parent'])+')') if r[5]>0]
                    if len(primary)!=1 or primary[0][1]!=step['parentColumn'] or primary[0][2].upper()!='INTEGER': raise ValueError('parent must have one INTEGER primary key')
                if step['op']=='createIndex':
                    columns={r[1] for r in db.execute('PRAGMA table_info('+ident(step['table'])+')')}
                    if step['column'] not in columns: raise sqlite3.OperationalError('Index column does not exist')
                db.execute(sql)
            after=counts()
            if any(after.get(k)!=v for k,v in before.items()): raise ValueError('existing row counts changed')
            if db.execute('PRAGMA foreign_key_check').fetchone() is not None: raise ValueError('foreign key violation after migration')
            if db.execute('PRAGMA quick_check').fetchall()!=[('ok',)]: raise ValueError('integrity check failed after migration')""")
# The UI continues to use the same encrypted pre-migration copy and native
# migration callback. Schema and row counts are metadata only, never row data.
canvas_patch('lib/module_migration_page.dart',"String operation='addColumn',type='TEXT',name='',status='';Uint8List? database;bool busy=false;","""String operation='addColumn',type='TEXT',name='',status='',scope='schedule';Uint8List? database;bool busy=false;
 Map<String,dynamic>? schema;
 static const scopes={'schedule':'جدولي','records':'سجلي','lists':'قوائمي','questions':'أسئلتي','khattati':'خطتي','library':'المناهج','notifications':'جرس المعلم','schoolTools':'مركز المعلم'};
 List<Map<String,dynamic>> get tables=>(schema?['tables'] as List? ?? []).map((t)=>Map<String,dynamic>.from(t as Map)).toList();
 Future<void> inspect(Uint8List data)async{
   final raw=await const MethodChannel('madrasati/module_migration').invokeMethod<Map>('inspectCopy',{'database':data});
   if(raw==null||raw['version'] is! int||raw['tables'] is! List)throw const FormatException('تعذر فحص المخطط');
   if(!mounted)return;
   final version=raw['version'] as int;
   setState((){schema=Map<String,dynamic>.from(raw);from.text=version.toString();to.text=(version+1).toString();table.clear();column.clear();newColumn.clear();steps.clear();status='تم فحص المخطط وعدد السجلات؛ اختر الجدول';});
 }
 Widget schemaView()=>Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
   const ListTile(leading:Icon(Icons.storage_outlined),title:Text('المخطط الفعلي للنسخة المختارة')),
   if(schema==null)const Text('اختر قاعدة سليمة لعرض مخططها دون قراءة محتوى السجلات.'),
   for(final t in tables)ExpansionTile(title:Text(t['name'].toString()),subtitle:Text('${t['rows']} سجل • ${(t['columns'] as List).length} عمود'),children:[
     OutlinedButton.icon(onPressed:busy?null:()=>setState(()=>table.text=t['name'] as String),icon:const Icon(Icons.check),label:const Text('اختيار الجدول')),
     for(final raw in t['columns'] as List)ListTile(title:Text(raw['name'].toString()),subtitle:Text('${raw['type']}${raw['pk']!=0?' • مفتاح أساسي':''}${raw['required']==true?' • إلزامي':''}'),onTap:busy?null:()=>setState((){if(operation=='createRelatedTable'){column.text=t['name'] as String;newColumn.text=raw['name'] as String;}else{table.text=t['name'] as String;column.text=raw['name'] as String;}})),
     for(final rel in (t['relations'] as List? ?? []))ListTile(leading:const Icon(Icons.account_tree_outlined),title:Text("${rel['from']} → ${rel['table']}.${rel['to']??'PK'}"),subtitle:Text("علاقة فعلية • حذف: ${rel['onDelete']}")),
   ]),
 ])));""")
canvas_patch('lib/module_migration_page.dart',"if(mounted)setState((){database=b;name=f.name;status='تم اختيار نسخة قاعدة البيانات';});","if(mounted){setState((){busy=true;schema=null;database=null;steps.clear();name=f.name;status='فحص المخطط...';});try{await inspect(b);if(mounted)setState(()=>database=b);}finally{if(mounted)setState(()=>busy=false);}}")
canvas_patch('lib/module_migration_page.dart',"if(!valid.hasMatch(table.text.trim())||!valid.hasMatch(column.text.trim())||operation=='renameColumn'&&!valid.hasMatch(newColumn.text.trim()))","if(!valid.hasMatch(table.text.trim())||operation!='createTable'&&!valid.hasMatch(column.text.trim())||['renameColumn','createIndex','createRelatedTable'].contains(operation)&&!valid.hasMatch(newColumn.text.trim()))")
canvas_patch('lib/module_migration_page.dart',"setState(()=>steps.add(operation=='addColumn'?{'op':operation,'table':table.text.trim(),'column':column.text.trim(),'type':type}:{'op':operation,'table':table.text.trim(),'from':column.text.trim(),'to':newColumn.text.trim()}));","""setState(()=>steps.add(switch(operation){
 'createTable'=>{'op':operation,'table':table.text.trim()},
 'createIndex'=>{'op':operation,'table':table.text.trim(),'column':column.text.trim(),'index':newColumn.text.trim()},
 'createRelatedTable'=>{'op':operation,'table':table.text.trim(),'parent':column.text.trim(),'parentColumn':newColumn.text.trim()},
 'addColumn'=>{'op':operation,'table':table.text.trim(),'column':column.text.trim(),'type':type},
 _=>{'op':operation,'table':table.text.trim(),'from':column.text.trim(),'to':newColumn.text.trim()}
 }));""")
canvas_patch('lib/module_migration_page.dart',"fileName:'module-db-before.mdsb'","fileName:'${scope}-db-before.mdsb'")
canvas_patch('lib/module_migration_page.dart',"fileName:'module-db-v$b.sqlite'","fileName:'${scope}-db-v$b.sqlite'")
canvas_patch('lib/module_migration_page.dart',"OutlinedButton(onPressed:busy?null:pick,child:Text(name.isEmpty?'اختيار قاعدة البيانات':name)),","""DropdownButtonFormField<String>(initialValue:scope,decoration:const InputDecoration(labelText:'القسم صاحب القاعدة'),items:[for(final e in scopes.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:busy?null:(v){if(v!=null)setState((){scope=v;schema=null;database=null;steps.clear();name='';status='';});}),
 OutlinedButton(onPressed:busy?null:pick,child:Text(name.isEmpty?'اختيار قاعدة البيانات':name)),schemaView(),""")
canvas_patch('lib/module_migration_page.dart',"DropdownMenuItem(value:'renameColumn',child:Text('إعادة تسمية عمود'))]","DropdownMenuItem(value:'renameColumn',child:Text('إعادة تسمية عمود')),DropdownMenuItem(value:'createTable',child:Text('إنشاء جدول بمعرف أساسي')),DropdownMenuItem(value:'createIndex',child:Text('إنشاء فهرس للبحث')),DropdownMenuItem(value:'createRelatedTable',child:Text('إنشاء جدول تابع بعلاقة فعلية'))]")
canvas_patch('lib/module_migration_page.dart',"TextField(controller:column,decoration:const InputDecoration(labelText:'اسم العمود')),if(operation=='renameColumn')TextField(controller:newColumn,decoration:const InputDecoration(labelText:'اسم العمود الجديد'))else DropdownButton<String>","if(operation=='createRelatedTable')const Text('اكتب اسم الجدول الجديد، ثم اختر الجدول الأب ومفتاحه الأساسي INTEGER. يُنشأ parent_id إلزامي ويرفض حذف الأب المرتبط.'),if(operation!='createTable')TextField(controller:column,decoration:InputDecoration(labelText:operation=='createRelatedTable'?'اسم الجدول الأب':'اسم العمود')),if(['renameColumn','createIndex','createRelatedTable'].contains(operation))TextField(controller:newColumn,decoration:InputDecoration(labelText:operation=='createRelatedTable'?'المفتاح الأساسي للأب':operation=='createIndex'?'اسم الفهرس':'اسم العمود الجديد'))else if(operation=='addColumn')DropdownButton<String>")
# Both bridges validate that existing row counts are preserved. Test additive
# operations, including rollback after an invalid index, on actual SQLite.
canvas_patch('tools/test_module_tools.py',"if __name__=='__main__':unittest.main()",""" def test_additive_schema(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); db=p/'source.db'
   with sqlite3.connect(db) as c:
    c.execute('CREATE TABLE students(id INTEGER PRIMARY KEY, name TEXT)')
    c.execute("INSERT INTO students VALUES(1,'تلميذ')")
    c.execute('PRAGMA user_version=1')
   migrate(db,{'from':1,'to':2,'steps':[{'op':'createTable','table':'attendance'},{'op':'addColumn','table':'attendance','column':'student_id','type':'INTEGER'},{'op':'createIndex','table':'attendance','column':'student_id','index':'attendance_student'}]},p/'before.db')
   with sqlite3.connect(db) as c:
    self.assertEqual(c.execute('SELECT name FROM students').fetchone()[0],'تلميذ')
    self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],2)
    self.assertEqual(c.execute("SELECT count(*) FROM sqlite_master WHERE name='attendance_student'").fetchone()[0],1)
   with self.assertRaises(sqlite3.Error):
    migrate(db,{'from':2,'to':3,'steps':[{'op':'createTable','table':'notes'},{'op':'createIndex','table':'notes','column':'missing','index':'notes_ix'}]},p/'before2.db')
   with sqlite3.connect(db) as c:
    self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],2)
    self.assertEqual(c.execute("SELECT count(*) FROM sqlite_master WHERE name='notes'").fetchone()[0],0)
 def test_create_real_foreign_key(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); db=p/'source.db'
   with sqlite3.connect(db) as c:
    c.execute('CREATE TABLE students(id INTEGER PRIMARY KEY)')
    c.execute('INSERT INTO students VALUES(1)')
    c.execute('PRAGMA user_version=1')
   migrate(db,{'from':1,'to':2,'steps':[{'op':'createRelatedTable','table':'attendance','parent':'students','parentColumn':'id'}]},p/'before.db')
   with sqlite3.connect(db) as c:
    c.execute('PRAGMA foreign_keys=ON')
    c.execute('INSERT INTO attendance VALUES(1,1)')
    self.assertEqual(c.execute('PRAGMA foreign_key_list(attendance)').fetchone()[2:5],('students','parent_id','id'))
    with self.assertRaises(sqlite3.IntegrityError): c.execute('INSERT INTO attendance VALUES(2,999)')
    with self.assertRaises(sqlite3.IntegrityError): c.execute('DELETE FROM students WHERE id=1')
   with self.assertRaises(ValueError):
    migrate(db,{'from':2,'to':3,'steps':[{'op':'createRelatedTable','table':'invalid','parent':'attendance','parentColumn':'parent_id'}]},p/'before2.db')
   with sqlite3.connect(db) as c:
    self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],2)
    self.assertEqual(c.execute("SELECT count(*) FROM sqlite_master WHERE name='invalid'").fetchone()[0],0)
 def test_reject_orphaned_relationship(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); db=p/'source.db'
   with sqlite3.connect(db) as c:
    c.execute('CREATE TABLE students(id INTEGER PRIMARY KEY)')
    c.execute('CREATE TABLE attendance(id INTEGER PRIMARY KEY, student_id INTEGER REFERENCES students(id))')
    c.execute('INSERT INTO attendance VALUES(1,99)')
    c.execute('PRAGMA user_version=1')
   with self.assertRaises(ValueError):
    migrate(db,{'from':1,'to':2,'steps':[{'op':'addColumn','table':'attendance','column':'notes','type':'TEXT'}]},p/'before.db')
   with sqlite3.connect(db) as c:
    self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],1)
    self.assertEqual(c.execute('SELECT student_id FROM attendance').fetchone()[0],99)
    self.assertNotIn('notes',[r[1] for r in c.execute('PRAGMA table_info(attendance)')])
if __name__=='__main__':unittest.main()""")
print('Studio: section-scoped real SQLite schema inspection, additive tables/indexes and row-count validation integrated.')


# Measure the same physical canvas used by the exporters. Rulers are visual
# aids only; they never appear in the exported document.
p=root/'lib/print_template_page.dart'
s=p.read_text(encoding='utf-8')
s+="""

class PrintRuler extends CustomPainter {
  const PrintRuler({required this.points,required this.horizontal,required this.color});
  final double points;
  final bool horizontal;
  final Color color;
  @override void paint(Canvas canvas,Size size){
    final mm=points*25.4/72;
    if(mm<=0||!mm.isFinite)return;
    final length=horizontal?size.width:size.height;
    final cross=horizontal?size.height:size.width;
    final pen=Paint()..color=color..strokeWidth=.6;
    canvas.save();canvas.clipRect(Offset.zero&size);
    for(var i=0;i<=mm;i+=5){
      final at=i/mm*length,major=i%20==0,tick=major?8.0:4.0;
      if(horizontal)canvas.drawLine(Offset(at,cross-tick),Offset(at,cross),pen);
      else canvas.drawLine(Offset(cross-tick,at),Offset(cross,at),pen);
      if(major){
        final label=TextPainter(text:TextSpan(text:i.toString(),style:TextStyle(fontSize:8,color:color)),textDirection:TextDirection.ltr)..layout();
        label.paint(canvas,horizontal?Offset(at+1,0):Offset(0,at+1));
      }
    }
    canvas.restore();
  }
  @override bool shouldRepaint(covariant PrintRuler oldDelegate)=>oldDelegate.points!=points||oldDelegate.horizontal!=horizontal||oldDelegate.color!=color;
}
"""
p.write_text(s,encoding='utf-8')
# Manual row break after the last reserved cover row. Sheet XML uses the
# documented rowBreaks position, before drawing, not a fake page caption.
p=root/'lib/advanced_forms_export.dart'
s=p.read_text(encoding='utf-8')
before='</headerFooter>${anchors.isEmpty?'
after="""</headerFooter>${full?'<rowBreaks count=\"1\" manualBreakCount=\"1\"><brk id=\"$reserve\" min=\"0\" max=\"16383\" man=\"1\"/></rowBreaks>':''}${anchors.isEmpty?"""
# Dart is in a single-quoted string with interpolation; the expressions can
# contain ordinary single-quoted literals.
assert s.count(before)==1,'Excel row break anchor'
s=s.replace(before,after.replace("\\\\'","'").replace("\\'","'"),1)
p.write_text(s,encoding='utf-8')
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'", """ test('full-page Office canvas generates a real page or row break',(){
 final p=mediaPage(),t=p['printTemplate'] as Map;
 t['canvasFullPage']=true;
 t['canvas']=[{'kind':'text','x':0,'y':0,'w':100,'h':20,'text':'Cover'}];
 final word=ZipDecoder().decodeBytes(AdvancedFormsExport.word(p));
 final doc=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
 expect(doc.descendants.whereType<XmlElement>().any((e)=>e.name.local=='br'&&e.getAttribute('w:type')=='page'),true);
 final excel=ZipDecoder().decodeBytes(AdvancedFormsExport.excel(p));
 final sheet=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/worksheets/sheet1.xml').content as List<int>));
 final br=sheet.descendants.whereType<XmlElement>().singleWhere((e)=>e.name.local=='brk');
 final reserved=int.parse(br.getAttribute('id')!);
 expect(reserved,greaterThan(1));
 final rows=sheet.descendants.whereType<XmlElement>().where((e)=>e.name.local=='row').take(reserved);
 expect(rows.every((e)=>double.parse(e.getAttribute('ht')!)<=280.0),true);
 });
 test('old profiles do not embed images silently'""")
print('Studio: physical canvas rulers and full-page Office design with real page-break markers integrated.')


# Pass the live section-specific toolbar definition to native nested routes.
canvas_patch('lib/native_preview/native_section.dart',"toolId:tool,appearance:widget.appearance,liveAppearance:widget.liveAppearance,sharedEditor:editor","toolId:tool,appearance:widget.appearance,liveAppearance:widget.liveAppearance,sharedEditor:editor,liveCustomControls:widget.liveCustomControls")
canvas_patch('test/native_custom_controls_test.dart'," test('custom native button clone retains ordered actions but has distinct identity',(){",""" test('custom buttons are scoped to distinct native screens and cannot reopen their own screen',(){
   final r=<String,dynamic>{'id':'custom_1','label':'انتقال','color':'#176B59','icon':'book','visible':true,'placement':'khattati/search','actions':[{'type':'route','target':'khattati/calendar'}]};
   expect(NativeCustomControls.forScope([r],'khattati'),hasLength(1));
   expect(NativeCustomControls.onScreen(r,'khattati','search'),true);
   expect(NativeCustomControls.onScreen(r,'khattati',null),false);
   expect(NativeCustomControls.onScreen(r,'khattati','calendar'),false);
   expect(()=>NativeCustomControls.forScope([r],'records'),throwsFormatException);
   expect(()=>NativeCustomControls.read([{...r,'actions':[{'type':'route','target':'khattati/search'}]}]),throwsFormatException);
 });
 test('custom native button clone retains ordered actions but has distinct identity',(){""")
print('Studio: custom controls have validated native-screen placement and cannot navigate to their own location.')


# Administrative tools are existing persistent local forms with their real
# workflow, calculation and print engines, not duplicates of native sections.
# Only selected page IDs enter the local design; records are never published.
(root/'lib/teacher_form_links.dart').write_text("""import 'package:flutter/material.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'advanced_forms_model.dart';
import 'advanced_forms_page.dart';

class TeacherFormLinks {
  static List<String> read(Object? raw){
    if(raw==null)return [];
    if(raw is! List||raw.length>20||raw.any((v)=>!AdvancedForms.id(v))||raw.toSet().length!=raw.length)throw const FormatException('روابط الأدوات الإدارية غير صالحة');
    return raw.cast<String>().toList();
  }
  static Future<List<Map<String,dynamic>>> load()async{
    final raw=await SharedPreferencesAsync().getString(AdvancedForms.key);
    return AdvancedForms.maps((raw==null?AdvancedForms.empty():AdvancedForms.decode(raw))['pages']);
  }
}

class TeacherFormLinkEditor extends StatefulWidget{
  const TeacherFormLinkEditor({super.key,required this.initial});
  final Object? initial;
  @override State<TeacherFormLinkEditor> createState()=>_TeacherFormLinkEditorState();
}
class _TeacherFormLinkEditorState extends State<TeacherFormLinkEditor>{
  late final ids=TeacherFormLinks.read(widget.initial);
  late Future<List<Map<String,dynamic>>> source=TeacherFormLinks.load();
  Future<void> create()async{
    await Navigator.of(context).push(MaterialPageRoute<void>(builder:(_)=>const AdvancedFormsPage()));
    if(mounted)setState(()=>source=TeacherFormLinks.load());
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('الأدوات الإدارية المرتبطة')),body:FutureBuilder<List<Map<String,dynamic>>>(future:source,builder:(c,s){
    if(s.hasError)return Center(child:Text('تعذر فتح مساحة العمل: ${s.error}'));
    if(!s.hasData)return const Center(child:CircularProgressIndicator());
    final pages=s.data!,byId={for(final p in pages)p['id']:p};
    return ListView(padding:const EdgeInsets.all(12),children:[
      const Text('اختر نماذج الإدارة التي تريد فتحها من مركز المعلم. تستخدم النماذج بيانات مساحة العمل المحلية الفعلية وقواعدها وتقاريرها؛ لا تتصل ببيانات مدرسة في تطبيق آخر.'),
      FilledButton.tonalIcon(onPressed:create,icon:const Icon(Icons.add_box_outlined),label:const Text('إنشاء أو تحرير نموذج فعلي')),
      const SizedBox(height:12),
      if(ids.isNotEmpty)...[
        const Text('الأدوات المختارة — اسحب للترتيب'),
        ReorderableListView.builder(shrinkWrap:true,physics:const NeverScrollableScrollPhysics(),itemCount:ids.length,onReorder:(a,b)=>setState((){if(b>a)b--;ids.insert(b,ids.removeAt(a));}),itemBuilder:(c,i){
          final id=ids[i],page=byId[id];
          return Card(key:ValueKey(id),child:ListTile(leading:const Icon(Icons.assignment_outlined),title:Text(page?['title']?.toString()??'نموذج غير متاح'),subtitle:Text(page==null?'قد يكون حُذف من مساحة العمل':'${(page['fields'] as List).length} حقل • ${(page['rows'] as List).length} سجل'),trailing:IconButton(tooltip:'إزالة الرابط فقط',icon:const Icon(Icons.link_off),onPressed:()=>setState(()=>ids.removeAt(i)))));
        }),
      ],
      for(final page in pages.where((p)=>!ids.contains(p['id'])))Card(child:ListTile(leading:const Icon(Icons.table_chart_outlined),title:Text(page['title'].toString()),subtitle:const Text('ربط النموذج من دون نسخه'),trailing:IconButton(tooltip:'إضافة إلى مركز المعلم',onPressed:ids.length>=20?null:()=>setState(()=>ids.add(page['id'] as String)),icon:const Icon(Icons.add_link)))),
      if(pages.isEmpty)const Text('أنشئ نموذجاً إدارياً أولاً، ثم أضفه إلى المركز.'),
      FilledButton.icon(onPressed:()=>Navigator.pop(context,TeacherFormLinks.read(ids)),icon:const Icon(Icons.save),label:const Text('حفظ روابط الأدوات في المسودة')),
    ]);
  }));
}
class TeacherFormsPanel extends StatefulWidget{
  const TeacherFormsPanel({super.key,required this.ids});
  final List<String> ids;
  @override State<TeacherFormsPanel> createState()=>_TeacherFormsPanelState();
}
class _TeacherFormsPanelState extends State<TeacherFormsPanel>{
  late Future<List<Map<String,dynamic>>> source=TeacherFormLinks.load();
  @override void didUpdateWidget(covariant TeacherFormsPanel oldWidget){
    super.didUpdateWidget(oldWidget);
    if(oldWidget.ids.join('|')!=widget.ids.join('|'))source=TeacherFormLinks.load();
  }
  @override Widget build(BuildContext context){
    if(widget.ids.isEmpty)return const SizedBox.shrink();
    return FutureBuilder<List<Map<String,dynamic>>>(future:source,builder:(c,s){
      if(s.hasError)return ListTile(title:Text('تعذر قراءة تعريفات الأدوات المحلية: ${s.error}'),trailing:IconButton(tooltip:'إعادة المحاولة',onPressed:()=>setState(()=>source=TeacherFormLinks.load()),icon:const Icon(Icons.refresh)));
      if(!s.hasData)return const LinearProgressIndicator();
      final pages={for(final p in s.data!)p['id']:p};
      return Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
        const ListTile(leading:Icon(Icons.admin_panel_settings_outlined),title:Text('الأدوات الإدارية المحلية'),subtitle:Text('نماذج محفوظة في مساحة عمل الإدارة وليست بيانات تجريبية')),
        for(var i=0;i<widget.ids.length;i++)if(pages[widget.ids[i]]==null)
          Card(child:ListTile(leading:const Icon(Icons.link_off),title:const Text('أداة مرتبطة غير متاحة'),subtitle:const Text('حُذف النموذج أو لم يعد موجوداً؛ عدّل الرابط من محرر مركز المعلم.'),trailing:IconButton(tooltip:'تحديث الأدوات',onPressed:()=>setState(()=>source=TeacherFormLinks.load()),icon:const Icon(Icons.refresh))))
        else
          Card(color:Color.alphaBlend(const [Color(0xff356bd3),Color(0xff168d73),Color(0xff8056c5),Color(0xffb65e2c)][i%4].withValues(alpha:.10),Theme.of(context).colorScheme.surface),child:ListTile(
            leading:const Icon(Icons.assignment_outlined),
            title:Text(pages[widget.ids[i]]!['title'].toString()),
            subtitle:const Text('السجلات والتحقق والحسابات والطباعة'),
            trailing:const Icon(Icons.chevron_left),
            onTap:()async{
              final id=widget.ids[i];
              await Navigator.of(context).push(MaterialPageRoute<void>(builder:(_)=>AdvancedFormsPage(initialPageId:id)));
              if(mounted)setState(()=>source=TeacherFormLinks.load());
            })),
      ]);
    });
  }
}
""",encoding='utf-8')
# Do not change the actual record save path or the form editor. Deep-link
# to a selected existing form, and show an explicit missing-page message.
canvas_patch('lib/advanced_forms_page.dart',"const AdvancedFormsPage({super.key,this.legacy=const {},this.openNative,this.openAction});","const AdvancedFormsPage({super.key,this.legacy=const {},this.openNative,this.openAction,this.initialPageId});\n  final String? initialPageId;")
canvas_patch('lib/advanced_forms_page.dart',"final last=await prefs.getString('manager_advanced_last_page');selected=pages.any((p)=>p['id']==last)?last:pages.isEmpty?null:pages.first['id'] as String;","final last=widget.initialPageId??await prefs.getString('manager_advanced_last_page');if(widget.initialPageId!=null&&!pages.any((p)=>p['id']==last)){selected=null;message='النموذج المرتبط غير موجود؛ عدّل الرابط في مركز المعلم.';}else{selected=pages.any((p)=>p['id']==last)?last:pages.isEmpty?null:pages.first['id'] as String;}")
# Avoid a circular dependency between validation, widgets and data by
# validating the ID list here; the UI helper uses exactly the same bounds.
canvas_patch('lib/local_functional.dart',"      default:if(map.isNotEmpty)invalid(scope);","""      case 'schoolTools':
        keys(['formLinks']);
        final ids=map['formLinks'];
        if(map.containsKey('formLinks')&&(ids is! List||ids.length>20||ids.any((v)=>v is! String||!RegExp(r'^[a-z][a-z0-9_]{2,79}$').hasMatch(v))||ids.toSet().length!=ids.length))invalid('formLinks');
        break;
      default:if(map.isNotEmpty)invalid(scope);""")
canvas_patch('lib/functional_workbench.dart',"import 'local_functional.dart';","import 'local_functional.dart';\nimport 'teacher_form_links.dart';")
canvas_patch('lib/functional_workbench.dart',"  Future<void> parameters()async{","""  Future<void> teacherForms()async{
    final local=LocalFunctional.read('schoolTools',draft[LocalFunctional.key]);
    final ids=await Navigator.of(context).push<List<String>>(MaterialPageRoute(builder:(_)=>TeacherFormLinkEditor(initial:local['formLinks'])));
    if(ids!=null&&mounted)setLocal({...local,'formLinks':ids});
  }
  Future<void> parameters()async{""")
canvas_patch('lib/functional_workbench.dart',"      if(scope=='schoolTools')const Text('لا يوجد بعد عقد لتعديل قواعد الحقول والحسابات الأصلية لهذا القسم.","      if(scope=='schoolTools')entry(Icons.admin_panel_settings_outlined,'ربط الأدوات الإدارية المحلية','إنشاء النماذج الحقيقية وربط سجلاتها وحساباتها وتقاريرها بالمركز',teacherForms),\n      if(scope=='schoolTools')const Text('قواعد الأدوات الأصلية الأخرى ما زالت محدودة.")
canvas_patch('lib/native_preview/native_section.dart',"import '../local_functional.dart';","import '../local_functional.dart';\nimport '../teacher_form_links.dart';")
canvas_patch('lib/native_preview/native_section.dart',"return TeacherHubPage(design:settings,","return TeacherHubPage(design:settings,extraCards:TeacherFormsPanel(ids:TeacherFormLinks.read(LocalFunctional.read('schoolTools',settings[LocalFunctional.key])['formLinks'])),")
(root/'test/teacher_form_links_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import '../lib/local_functional.dart';
import '../lib/teacher_form_links.dart';
void main(){
 test('teacher form IDs preserve ordered links and reject malformed or duplicated IDs',(){
   final ids=['page_one','page_two'];
   expect(TeacherFormLinks.read(ids),ids);
   expect(LocalFunctional.read('schoolTools',{'formLinks':ids})['formLinks'],ids);
   expect(()=>TeacherFormLinks.read(['page_one','page_one']),throwsFormatException);
   expect(()=>LocalFunctional.read('schoolTools',{'formLinks':['../private']}),throwsFormatException);
 });
}
""",encoding='utf-8')
print('Studio: teacher center can link existing local administrative forms without copying records or bypassing the original save engine.')

# Phase-four custom controls use actual Material callbacks for every variant.
(root/'test/native_custom_variants_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../lib/native_custom_controls.dart';
Map<String,dynamic> row(String variant)=>{'id':'custom_test','label':'تشغيل','color':'#176B59','icon':'book','visible':true,'variant':variant,'actions':[{'type':'route','target':'khattati/search'}]};
void main(){
 test('variants survive cloning and invalid variants are rejected',(){
   for(final v in NativeCustomControls.variants.keys){
     final r=row(v);
     expect(NativeCustomControls.read([r]).single['variant'],v);
     final copy=NativeCustomControls.duplicate(r,'custom_copy');
     expect(copy['variant'],v);
     expect(copy['actions'],r['actions']);
   }
   expect(()=>NativeCustomControls.read([row('unknown')]),throwsFormatException);
   final old=row('filled')..remove('variant');
   expect(NativeCustomControls.read([old]),hasLength(1));
 });
 testWidgets('every button variant executes the same callback and respects disabled state',(tester)async{
   var count=0;
   for(final v in NativeCustomControls.variants.keys){
     final before=count;
     final r=row(v);
     await tester.pumpWidget(MaterialApp(home:Scaffold(body:NativeCustomControls.button(r,()=>count++))));
     await tester.tap(v=='icon'?find.byTooltip('تشغيل'):find.text('تشغيل'));
     await tester.pump();
     expect(count,before+1);
     await tester.pumpWidget(MaterialApp(home:Scaffold(body:NativeCustomControls.button(r,null))));
     await tester.tap(v=='icon'?find.byTooltip('تشغيل'):find.text('تشغيل'),warnIfMissed:false);
     await tester.pump();
     expect(count,before+1);
   }
 });
}
""",encoding='utf-8')
print('Studio: native custom button variants preserve their actual callbacks and disabled state.')

# Phase 4: validated batch style transactions, preserving native callbacks.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"""  void setStyle(String id,Map<String,dynamic> style){
    if(!editable)throw StateError('المعاينة للقراءة فقط');
    if(!RegExp""","""  void setStyle(String id,Map<String,dynamic> style)=>setStyles({id:style});
  void _validateStyle(String id,Map<String,dynamic> style){
    if(!RegExp""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"""    final next=snapshot;
    if(style.isEmpty){next.remove(id);}else{next[id]=_copy(style);}
    if(next.length>600)throw const FormatException('بلغت المسودة حد العناصر');
    if(jsonEncode(next)==jsonEncode(_styles))return;
    final previous=snapshot;_commit(next);_undo.add(previous);if(_undo.length>100)_undo.removeAt(0);_redo.clear();notifyListeners();
  }""","""  }
  bool hasStyle(String id)=>_styles.containsKey(id);
  void setStyles(Map<String,Map<String,dynamic>> changes){
    if(!editable)throw StateError('المعاينة للقراءة فقط');
    if(changes.length>600)throw const FormatException('حدد ٦٠٠ عنصر أو أقل في العملية الواحدة');
    if(changes.isEmpty)return;
    final next=snapshot;
    for(final entry in changes.entries){
      _validateStyle(entry.key,entry.value);
      if(entry.value.isEmpty){next.remove(entry.key);}else{next[entry.key]=_copy(entry.value);}
    }
    if(next.length>600)throw const FormatException('بلغت المسودة حد العناصر');
    if(jsonEncode(next)==jsonEncode(_styles))return;
    final previous=snapshot;
    _commit(next);
    _undo.add(previous);if(_undo.length>100)_undo.removeAt(0);
    _redo.clear();notifyListeners();
  }
  void applyVisualTo(Iterable<String> ids,{required bool reset}){
    if(!reset&&!canPaste)throw StateError('انسخ مظهر عنصر أولاً');
    final changes=<String,Map<String,dynamic>>{};
    for(final id in ids.toSet()){
      final existing=style(id);
      changes[id]=reset?{if(existing.containsKey('destination'))'destination':existing['destination'],if(existing.containsKey('actions'))'actions':existing['actions']}:pasteVisual(existing);
    }
    setStyles(changes);
  }""")
p=root/'lib/native_preview/native_section.dart'
s=p.read_text(encoding='utf-8')
start=s.index('  Future<void> elementIndex()async{')
end=s.index('  Future<Widget> buildNative()async{',start)
assert 1000<end-start<8000,'Phase 4 element index source changed'
s=s[:start]+"""  Future<void> elementIndex()async{
    final observed={for(final e in editor.observed.where((e)=>e.id.startsWith('native/${widget.scope}/')))e.id:e};
    final entries=<String,NativeElement>{
      for(final site in nativeSiteCatalog.entries.where((e)=>e.key.startsWith('native/${widget.scope}/')))
        site.key:NativeElement(id:site.key,title:site.value,child:const SizedBox.shrink(),redirectable:nativeRedirectableSites.contains(site.key)),
      ...observed,
    };
    final indexed=entries.values.toList()..sort((a,b)=>a.title.compareTo(b.title));
    final terms={for(final e in indexed)e.id:'${e.title} ${e.id}'.toLowerCase()};
    var query='',filter='all',error='';
    final chosen=<String>{};
    final selected=await showDialog<NativeElement>(context:context,builder:(dialog)=>StatefulBuilder(builder:(context,refresh){
      final needle=query.trim().toLowerCase();
      final filtered=indexed.where((e)=>terms[e.id]!.contains(needle)&&(filter=='all'||filter=='modified'&&editor.hasStyle(e.id)||filter=='observed'&&observed.containsKey(e.id))).toList();
      void selectVisible(){
        refresh((){
          if(filtered.isNotEmpty&&filtered.every((e)=>chosen.contains(e.id))){
            chosen.removeAll(filtered.map((e)=>e.id));
          }else{
            chosen.addAll(filtered.map((e)=>e.id));
          }
        });
      }
      Future<void> apply(bool reset)async{
        if(chosen.isEmpty)return;
        final approved=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(
          title:Text(reset?'استعادة المظهر الأصلي':'لصق المظهر المحدد'),
          content:Text('تطبيق على ${chosen.length} عنصر. تبقى الوظائف والوجهات والإجراءات الأصلية أو المخصصة دون تغيير. يمكن التراجع عن العملية دفعة واحدة.'),
          actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('تطبيق'))]));
        if(approved!=true||!context.mounted)return;
        try{
          editor.applyVisualTo(chosen,reset:reset);
          refresh((){error='تم تطبيق المظهر على العناصر المحددة';chosen.clear();});
        }catch(e){refresh(()=>error=e.toString());}
      }
      return AlertDialog(title:Text('فهرس عناصر القسم • ${entries.length}'),content:SizedBox(width:560,height:470,child:Column(children:[
        TextField(decoration:const InputDecoration(labelText:'البحث بالعنصر أو ملف المصدر',prefixIcon:Icon(Icons.search)),onChanged:(v)=>refresh(()=>query=v)),
        Wrap(spacing:5,children:[
          for(final e in const {'all':'الكل','modified':'المعدلة','observed':'ظهرت أثناء المعاينة'}.entries)
            ChoiceChip(label:Text(e.value),selected:filter==e.key,onSelected:(_)=>refresh(()=>filter=e.key)),
        ]),
        Row(children:[Expanded(child:Text('النتائج: ${filtered.length} • المحدد: ${chosen.length}',maxLines:2)),TextButton(onPressed:filtered.isEmpty?null:selectVisible,child:const Text('تحديد النتائج'))]),
        if(error.isNotEmpty)Text(error,maxLines:2,overflow:TextOverflow.ellipsis),
        Expanded(child:filtered.isEmpty?const Center(child:Text('لا توجد عناصر مطابقة')):ListView.builder(itemCount:filtered.length,itemBuilder:(c,i){
          final e=filtered[i];
          return Card(child:ListTile(
            leading:Checkbox(value:chosen.contains(e.id),onChanged:(v)=>refresh((){if(v==true){chosen.add(e.id);}else{chosen.remove(e.id);}})),
            title:Text(e.title,maxLines:2,overflow:TextOverflow.ellipsis),
            subtitle:Text(editor.hasStyle(e.id)?'معدل • ${e.id}':e.id,maxLines:2,overflow:TextOverflow.ellipsis),
            trailing:IconButton(tooltip:'نسخ مظهر هذا العنصر',onPressed:editor.hasStyle(e.id)?()=>refresh((){editor.copyVisual(editor.style(e.id));error='تم نسخ المظهر فقط';}):null,icon:const Icon(Icons.copy_outlined)),
            onTap:()=>Navigator.pop(dialog,e)));
        })),
        Wrap(spacing:6,children:[
          OutlinedButton.icon(onPressed:chosen.isNotEmpty&&editor.canPaste?()=>apply(false):null,icon:const Icon(Icons.paste),label:const Text('لصق على المحدد')),
          OutlinedButton.icon(onPressed:chosen.isNotEmpty?()=>apply(true):null,icon:const Icon(Icons.restore),label:const Text('استعادة المحدد')),
          TextButton(onPressed:chosen.isEmpty?null:()=>refresh(()=>chosen.clear()),child:const Text('إلغاء التحديد')),
        ]),
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(dialog),child:const Text('إغلاق'))]);
    }));
    if(selected!=null&&mounted)await selected.edit(context,editor);
  }
"""+s[end:]
p.write_text(s,encoding='utf-8')
(root/'test/native_bulk_style_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
void main(){
 test('batch appearance is atomic, preserves routes and supports single undo',(){
   const a='native/records/a',b='native/records/b';
   var writes=0;
   final c=NativeElementController({a:{'radius':8,'destination':'records/0'},b:{'radius':10}},routes:{'records/0':'سجل'},onChanged:(_)=>writes++);
   c.copyVisual({'radius':22,'foreground':'#356BD3'});
   c.applyVisualTo([a,b,a],reset:false);
   expect(writes,1);
   expect(c.style(a),{'radius':22,'foreground':'#356BD3','destination':'records/0'});
   expect(c.style(b),{'radius':22,'foreground':'#356BD3'});
   expect(()=>c.setStyles({a:{'radius':4},b:{'radius':100}}),throwsFormatException);
   expect(writes,1);expect(c.style(a)['radius'],22);
   c.history(false);expect(c.style(a)['radius'],8);expect(c.style(b)['radius'],10);
   c.history(true);expect(c.style(b)['radius'],22);
   c.applyVisualTo([a,b],reset:true);
   expect(c.style(a),{'destination':'records/0'});
   expect(c.style(b),isEmpty);
   c.dispose();
 });
 test('batch rejected by owner does not change previous state or history',(){
   final c=NativeElementController({},onChanged:(_)=>throw const FormatException('rejected'));
   expect(()=>c.setStyles({'native/records/a':{'radius':12},'native/records/b':{'radius':14}}),throwsFormatException);
   expect(c.snapshot,isEmpty);expect(c.canUndo,false);
   c.dispose();
 });
}
""",encoding='utf-8')
print('Studio phase 4: searchable multi-selection and atomic visual transactions integrated.')

# Phase 4: show actual linked record values and bounded image previews directly
# on the free print canvas, with the same visibility contract as the exporters.
canvas_patch('lib/print_media.dart',"""  static List<ReportMedia> read(Map page){""","""  static Object? canvasValue(Map page,Map template,Map block){
    final fields=AdvancedForms.maps(page['fields']);
    final matching=fields.where((f)=>f['id']==block['fieldId']);
    if(matching.isEmpty)return null;
    final field=matching.first;
    // Older profiles omit columns; use the same empty-column default as
    // PrintTemplate.read without validating unrelated in-progress canvas edits.
    final columns=template['columns']??PrintTemplate.defaults['columns'];
    if(columns is! Map)return null;
    final column=columns[field['id']];
    if(column!=null&&column is! Map)return null;
    if(field['hidden']==true||column is Map&&column['hide']!=false)return null;
    final rows=AdvancedForms.maps(page['rows']).where((r)=>r['id']==block['rowId']);
    if(rows.isEmpty)return null;
    final values=rows.first['values'] as Map;
    if(!AdvancedForms.visible(field,values,fields))return null;
    final value=AdvancedForms.value(field,values,fields);
    if(block['kind']=='field'&&['image','file','attachment'].contains(field['type']))return null;
    if(block['kind']=='image'&&(template['includeImages']!=true||value is! Map||!['file','image'].contains(value['kind'])))return null;
    if(block['kind']=='attachment'&&(template['attachmentDetails']!=true||field['type']!='file'||value is! Map||value['kind']!='file'||value['name'] is! String||value['data'] is! String))return null;
    return value;
  }
  // The document prints a reference, not an executable embedded object.
  // The unchanged original bytes are exported by the existing report bundle.
  static String attachmentText(Map page,Map template,Map block){
    final value=canvasValue(page,template,block);
    if(value is! Map)return 'المرفق غير متاح';
    final fields=AdvancedForms.maps(page['fields']);
    final field=fields.firstWhere((f)=>f['id']==block['fieldId']);
    final row=AdvancedForms.maps(page['rows']).indexWhere((r)=>r['id']==block['rowId'])+1;
    return 'مرفق: '+(value['name'] as String)+' • سجل '+row.toString()+' • '+field['label'].toString();
  }
  static Uint8List? canvasImage(Object? value){
    if(value is! Map)return null;
    try{
      AdvancedForms.validateStored(value);
      final media=ReportMedia(0,0,'',value['name'] as String,base64Decode(value['data'] as String),value['kind'] as String);
      final d=media.dimensions;
      if(d==null||d.$1<=0||d.$2<=0||d.$1*d.$2>12000000)return null;
      return media.bytes;
    }catch(_){return null;}
  }
  static List<ReportMedia> read(Map page){""")
canvas_patch('lib/print_template_page.dart',"""  Widget blockPreview(Map b){
    if(b['kind']=='image')return const Icon(Icons.image_outlined);""","""  final canvasImages=<(String,String),Uint8List?>{};
  Widget blockPreview(Map b){
    if(b['kind']=='image'){
      final value=ReportMedia.canvasValue(p,t,b);
      if(value==null)return const Text('الصورة غير متاحة',maxLines:2,overflow:TextOverflow.ellipsis);
      final key=(b['rowId'] as String,b['fieldId'] as String);
      // Source records do not change inside this editor. Recheck visibility
      // on every build, but decode stored bytes only once for a linked cell.
      final bytes=canvasImages.putIfAbsent(key,()=>ReportMedia.canvasImage(value));
      if(bytes==null)return const Text('صورة غير صالحة',maxLines:2);
      return Image.memory(bytes,fit:BoxFit.contain,cacheWidth:240,errorBuilder:(_,__,___)=>const Icon(Icons.broken_image_outlined));
    }
    if(b['kind']=='attachment'){
      final content=ReportMedia.attachmentText(p,t,b);
      return Text(content,maxLines:3,textAlign:TextAlign.center,overflow:TextOverflow.ellipsis);
    }
    if(b['kind']=='field'){
      final value=ReportMedia.canvasValue(p,t,b);
      final align=switch(b['align']){'left'=>TextAlign.left,'right'=>TextAlign.right,_=>TextAlign.center};
      return SizedBox(width:double.infinity,child:Text(value==null?'الحقل غير متاح':AdvancedForms.display(value),maxLines:3,textAlign:align,overflow:TextOverflow.ellipsis));
    }""")
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'",""" test('canvas preview uses real linked content and never reveals hidden media',(){
   // Normalize the fixture through the same JSON round trip as stored forms.
   // Dart infers a narrower media-only map from the literal in mediaPage().
   final p=AdvancedForms.copy(mediaPage()),t=p['printTemplate'] as Map;
   final picture={'kind':'image','rowId':'row_001','fieldId':'photo'};
   final value=ReportMedia.canvasValue(p,t,picture);
   expect(ReportMedia.canvasImage(value),isNotNull);
   expect(ReportMedia.canvasValue(p,t,{...picture,'fieldId':'hidden_photo'}),isNull);
   expect(ReportMedia.canvasImage(ReportMedia.canvasValue(p,t,{...picture,'fieldId':'file_data'})),isNull);
   expect(ReportMedia.canvasValue(p,{...t,'includeImages':false},picture),isNull);
   expect(ReportMedia.canvasValue(p,{},picture),isNull);
   expect(ReportMedia.canvasImage(ReportMedia.canvasValue(p,{'includeImages':true},picture)),isNotNull);
   expect(ReportMedia.canvasValue(p,{'includeImages':true,'columns':false},picture),isNull);
   expect(ReportMedia.canvasValue(p,{'includeImages':true,'columns':{'photo':{'hide':true}}},picture),isNull);
   expect(ReportMedia.canvasValue(p,{'includeImages':true,'columns':{'photo':{}}},picture),isNull);
   expect(ReportMedia.canvasValue(p,{...t,'columns':{'photo':{'width':3,'label':'','hide':true}}},picture),isNull);
   (p['fields'] as List).add({'id':'label','label':'الاسم','type':'text','required':false,'hidden':false});
   ((p['rows'] as List).first['values'] as Map)['label']='قيمة فعلية';
   expect(ReportMedia.canvasValue(p,t,{'kind':'field','rowId':'row_001','fieldId':'label'}),'قيمة فعلية');
 });
 test('old profiles do not embed images silently'""")
print('Studio phase 4: real visible linked fields and cached bounded images in free print canvas.')

# Phase 4: keep the manifest tied to the original field and record IDs.
canvas_patch('lib/advanced_forms_export.dart',"'originalName':m.name,'bytes':m.bytes.length","'originalName':m.name,'bytes':m.bytes.length,'rowId':AdvancedForms.maps(p['rows'])[m.row-1]['id'],'fieldId':PrintTemplate.fields(p)[m.column]['id']")
canvas_patch('test/media_and_direct_actions_test.dart'," test('old profiles do not embed images silently'",""" test('positioned attachment reference uses real record and keeps original file in bundle',()async{
   final p=AdvancedForms.copy(mediaPage());
   final t=p['printTemplate'] as Map;
   final block=<String,dynamic>{'kind':'attachment','x':0,'y':0,'w':90,'h':30,'rowId':'row_001','fieldId':'file_data'};
   t['canvas']=[block];
   AdvancedForms.validatePage(p);
   final label=ReportMedia.attachmentText(p,t,block);
   expect(label,contains('note.txt'));
   expect(label,contains('المرفق'));
   expect(AdvancedFormsExport.canvasText(p,block),label);
   final bundle=ZipDecoder().decodeBytes(await AdvancedFormsExport.bundle(p));
   final pdf=bundle.files.firstWhere((f)=>f.name=='report.pdf');
   expect(ascii.decode((pdf.content as List<int>).take(4).toList()),'%PDF');
   final word=ZipDecoder().decodeBytes(bundle.files.firstWhere((f)=>f.name=='report.docx').content as List<int>);
   final excel=ZipDecoder().decodeBytes(bundle.files.firstWhere((f)=>f.name=='report.xlsx').content as List<int>);
   final wx=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
   final ex=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/drawings/drawing1.xml').content as List<int>));
   expect(wx.descendants.whereType<XmlElement>().where((e)=>e.name.local=='txbxContent').any((e)=>e.innerText.contains(label)),true);
   expect(ex.descendants.whereType<XmlElement>().where((e)=>e.name.local=='t').any((e)=>e.innerText==label),true);
   final manifest=jsonDecode(utf8.decode(bundle.files.firstWhere((f)=>f.name=='attachments.json').content as List<int>)) as List;
   final entry=manifest.singleWhere((m)=>m['fieldId']=='file_data') as Map;
   expect(entry['rowId'],'row_001');
   expect(utf8.decode(bundle.files.firstWhere((f)=>f.name==entry['file']).content as List<int>),'test');
   expect(ReportMedia.attachmentText(p,{...t,'attachmentDetails':false},block),'المرفق غير متاح');
   expect(ReportMedia.attachmentText(p,t,{...block,'fieldId':'hidden_photo'}),'المرفق غير متاح');
   expect(ReportMedia.attachmentText(p,{...t,'columns':{'file_data':{'hide':true}}},block),'المرفق غير متاح');
 });
 test('old profiles do not embed images silently'""")
print('Studio phase 4: placed native attachment references, exact record/field manifest IDs and export regression tests.')

# Phase 4: actual per-element geometry, within the original parent layout.
# Keep the original mounted widget/controller and callback; no synthetic copy.
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      }else if(entry.key=='padding'||entry.key=='borderWidth'){","""      }else if(['width','height','margin','iconSize'].contains(entry.key)){
        final (min,max)=switch(entry.key){'width'=>(80,600),'height'=>(44,160),'margin'=>(0,24),_=>(16,48)};
        if(value is! num||!value.isFinite||value<min||value>max)throw const FormatException('قياس عنصر غير صالح');
      }else if(entry.key=='padding'||entry.key=='borderWidth'){""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"number('borderWidth','سمك الإطار',0,6,1)]),","number('borderWidth','سمك الإطار',0,6,1),number('width','عرض العنصر (ضمن المساحة المتاحة)',80,600,160),number('height','الحد الأدنى للارتفاع',44,160,48),number('margin','الهامش الخارجي',0,24,0),number('iconSize','حجم الأيقونة',16,48,24)]),")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"    final font=(style['font'] as num?)?.toDouble();","""    final font=(style['font'] as num?)?.toDouble();
    final width=(style['width'] as num?)?.toDouble();
    final height=(style['height'] as num?)?.toDouble();
    final margin=(style['margin'] as num?)?.toDouble()??0;
    final iconSize=(style['iconSize'] as num?)?.toDouble();""")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      foregroundColor:enabledValue(filled?onFilled:accent),","      foregroundColor:enabledValue(filled?onFilled:accent),\n      iconSize:enabledValue(iconSize),")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"      iconTheme:base.iconTheme.copyWith(color:accent),","      iconTheme:base.iconTheme.copyWith(color:accent,size:iconSize),")
canvas_patch('preview_modules/card_settings/lib/native_element.dart',"    return Stack(fit:StackFit.passthrough,children:[","""    return Padding(padding:EdgeInsets.all(margin),child:ConstrainedBox(
      constraints:BoxConstraints(minWidth:width??0,maxWidth:width??double.infinity,minHeight:height??0),
      child:Stack(fit:StackFit.passthrough,children:[""")
p=root/'preview_modules/card_settings/lib/native_element.dart'
s=p.read_text(encoding='utf-8')
assert s.endswith('    ]);\n  }\n}\n'), 'Unexpected element stack ending'
p.write_text(s[:-len('    ]);\n  }\n}\n')]+'    ])));\n  }\n}\n',encoding='utf-8')

# Exercise native layout changes on a live input, not just the stored JSON.
(root/'test/native_element_geometry_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';
void main(){
 test('geometry round trips and rejects invalid transactions',(){
   const id='native/records/layout';
   final c=NativeElementController({},onChanged:(next)=>AppearanceDesign.readElements(next));
   final style={'width':180,'height':68,'margin':8,'iconSize':30};
   c.setStyle(id,style);
   expect(AppearanceDesign.readElements(c.snapshot)[id],style);
   expect(()=>c.setStyle(id,{'width':601}),throwsFormatException);
   expect(()=>c.setStyle(id,{'height':161}),throwsFormatException);
   expect(()=>c.setStyle(id,{'margin':25}),throwsFormatException);
   expect(()=>c.setStyle(id,{'iconSize':49}),throwsFormatException);
   expect(c.style(id),style);
   c.history(false);expect(c.style(id),isEmpty);
   c.history(true);expect(c.style(id),style);
   c.dispose();
 });
 testWidgets('actual field width and margin change without losing text or state',(t)async{
   const id='native/records/geometry';
   final c=NativeElementController({},onChanged:(_){});
   await t.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(id:id,title:'اسم التلميذ',longPress:false,child:TextFormField(initialValue:'الأصل')))))));
   final field=find.byType(TextFormField);
   await t.enterText(field,'قيمة غير محفوظة');
   final state=t.state(field);
   c.setStyle(id,{'width':180,'height':68,'margin':8});
   await t.pumpAndSettle();
   expect(t.getSize(find.byType(NativeElement)).width,196);
   expect(t.getSize(find.byType(NativeElement)).height,greaterThanOrEqualTo(84));
   expect(t.state(field),same(state));
   expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'قيمة غير محفوظة');
   c.history(false);await t.pumpAndSettle();
   expect(t.state(field),same(state));
   expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'قيمة غير محفوظة');
   await t.pumpWidget(const SizedBox.shrink());c.dispose();
 });
 testWidgets('geometry preserves enabled and disabled original button callbacks',(t)async{
   const id='native/questions/layout';
   final c=NativeElementController({id:{'width':160,'height':64,'iconSize':32}},onChanged:(_){});
   var calls=0;
   Widget view(VoidCallback? action)=>MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(id:id,title:'حفظ',child:FilledButton.icon(onPressed:action,icon:const Icon(Icons.save),label:const Text('حفظ')))))));
   await t.pumpWidget(view(()=>calls++));
   await t.tap(find.text('حفظ'));await t.pumpAndSettle();
   expect(calls,1);
   await t.pumpWidget(view(null));
   await t.tap(find.text('حفظ'),warnIfMissed:false);await t.pumpAndSettle();
   expect(calls,1);
   await t.pumpWidget(const SizedBox.shrink());c.dispose();
 });
}
""",encoding='utf-8')
print('Studio: independent native element geometry and preservation of live form state.')

(root/'test/native_custom_panels_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import '../lib/native_custom_controls.dart';
void main(){
  test('custom panels retain description, destination and distinct identity',(){
    final row=<String,dynamic>{'id':'custom_card','label':'ملفات التلاميذ','description':'فتح السجلات الأصلية','color':'#176B59','icon':'folder','visible':true,'variant':'card','actions':[{'type':'route','target':'records/0'}]};
    final copy=NativeCustomControls.duplicate(row,'custom_copy');
    expect(copy['description'],row['description']);
    expect(copy['actions'],row['actions']);
    expect(copy['id'],isNot(row['id']));
    expect(NativeCustomControls.isPanel(copy),true);
    expect(()=>NativeCustomControls.read([{...row,'description':List.filled(121,'x').join()}]),throwsFormatException);
  });
  for(final variant in ['card','tile']){
    testWidgets('custom $variant displays real description and runs only enabled action',(t)async{
      final row=<String,dynamic>{'label':'فتح السجل','description':'السجل الأصلي','icon':'folder','color':'#176B59','variant':variant};
      var calls=0;
      Widget app(VoidCallback? run)=>MaterialApp(home:Scaffold(body:Center(child:NativeCustomControls.button(row,run))));
      await t.pumpWidget(app(()=>calls++));
      expect(find.text('السجل الأصلي'),findsOneWidget);
      await t.tap(find.text('فتح السجل'));await t.pumpAndSettle();
      expect(calls,1);
      await t.pumpWidget(app(null));
      await t.tap(find.text('فتح السجل'),warnIfMissed:false);await t.pumpAndSettle();
      expect(calls,1);
      expect(t.takeException(),isNull);
    });
  }
}
""",encoding='utf-8')
print('Studio: functional custom cards and list entries with validated descriptions and original action routes.')

# Phase 5 evidence: open actual registered inner screens, not only the eight
# landing views. Keep separate screenshots; device-only routes are not claimed.
(root/'test/native_inner_routes_test.dart').write_text("""import 'dart:io';
import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/main.dart' show ManagerMaterialApp;
import '../lib/native_actions.dart';
import '../lib/native_preview/native_section.dart';
import '../lib/native_preview/asilati/main.dart' as questions;
import '../lib/native_preview/asilati/exams.dart' as exams;
import '../lib/native_preview/asilati/records.dart' as records;
import '../lib/native_preview/asilati/tools.dart' as tools;
import '../lib/native_preview/asilati/science_drawing.dart' as drawing;
import '../lib/native_preview/teacher_hub.dart';
import 'native_individual_audit_test.dart' as evidence;

void main(){
  final routes=<String,Type>{
    'questions/exams':exams.ExamList,
    'questions/bank':exams.BankPage,
    'questions/formula':tools.FormulaPage,
    'questions/draw':drawing.DrawingPage,
    'questions/table':tools.TablePage,
    'questions/grades':records.BooksPage,
    'questions/plans':records.PlansPage,
    'questions/schedule':records.SchedulePage,
    'questions/templates':exams.TemplatesPage,
    'questions/elements':exams.ElementLibrary,
    'questions/today':questions.TodayPage,
    'questions/schoolImport':exams.ExamEditor,
    'questions/importBook':records.BookEditor,
    'schoolTools/curriculum':CurriculumProgressPage,
  };
  for(final route in routes.entries){
    for(final dark in [false,true]){
      testWidgets('actual inner route ${route.key} dark=$dark',(t)async{
        evidence.phone(t);
        final (scope,tool)=NativeActions.parse(route.key);
        expect(NativeActions.enabled(route.key,{}),true);
        final target=find.byType(route.value);
        await t.runAsync(()async{
          await t.pumpWidget(RepaintBoundary(key:const ValueKey('studio-audit-capture'),
            child:ManagerMaterialApp(dark:dark,home:NativeSectionPreview(scope:scope,toolId:tool,
              settings:const {},sections:const {},dark:dark,onElementAppearanceChanged:(_){}))));
          final deadline=DateTime.now().add(const Duration(seconds:12));
          while(DateTime.now().isBefore(deadline)){
            await Future<void>.delayed(const Duration(milliseconds:50));
            await t.pump();
            if(target.evaluate().isNotEmpty||find.byType(ErrorWidget).evaluate().isNotEmpty||find.textContaining('تعذر فتح المعاينة:').evaluate().isNotEmpty)break;
          }
          await Directory('build/studio-visual-audit/inner').create(recursive:true);
        });
        await t.pump(const Duration(milliseconds:450));
        expect(target,findsOneWidget,reason:route.key);
        expect(find.byType(ErrorWidget),findsNothing);
        expect(t.takeException(),isNull,reason:route.key);
        final name=route.key.replaceAll('/','_')+'_'+(dark?'dark':'light');
        await evidence.capture(t,'inner/'+name+'_original');
        final controller=t.widget<NativeElementScope>(find.byType(NativeElementScope).first).notifier!;
        controller.toggle();await t.pump(const Duration(milliseconds:250));
        expect(target,findsOneWidget,reason:'editing ${route.key}');
        expect(t.takeException(),isNull);
        expect(find.byType(ErrorWidget),findsNothing);
        await evidence.capture(t,'inner/'+name+'_edit');
        controller.toggle();await t.pump(const Duration(milliseconds:250));
        expect(target,findsOneWidget,reason:'restore ${route.key}');
        expect(t.takeException(),isNull);
        debugPrint('AUDIT_INNER_NATIVE ${route.key} dark=$dark expected=${route.value}');
        await t.pumpWidget(const SizedBox.shrink());await t.pump();
      });
    }
  }
}
""",encoding='utf-8')
print('Studio phase 5: 28 real registered inner-route widget tests, 56 separate render captures; not exhaustive device testing.')
