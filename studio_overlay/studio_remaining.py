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
rep(p,"final v=literal(f!,s['value']);if(a=='divide'&&v==0)fail('القسمة على صفر');","""if(a=='round'){
          final n=literal(f!,s['value']);
          if(n is! num||n!=n.round()||n<0||n>4||s['source']!=null)fail('التقريب من صفر إلى أربع منازل');
        }else if(arithmetic.contains(a)&&s['source']!=null){
          if(fs[s['source']]?['type']!='number')fail('المعامل يجب أن يكون حقلاً رقمياً');
        }else{
          final v=literal(f!,s['value']);if(a=='divide'&&v==0)fail('القسمة على صفر');
        }""")
rep(p,"final y=literal(fs[c['field']]!,c['value']);","final y=c['source']==null?literal(fs[c['field']]!,c['value']):values[c['source']];\n    if(empty(y))return false;")
rep(p,"static RowWorkflowResult run(Map page,Map<String,dynamic> original){","static RowWorkflowResult run(Map page,Map<String,dynamic> original,{String event='update'}){\n    if(!['create','update'].contains(event))fail('حدث غير صالح');")
rep(p,"index++;final cs=(s['conditions'] as List).cast<Map>();","index++;final trigger=s['event']??'save';if(trigger!='save'&&trigger!=event){trace.add('$index: تخطي الحدث');continue;}final cs=(s['conditions'] as List).cast<Map>();")
rep(p,"final x=values[target],y=literal(f,s['value']);","final x=values[target],y=s['source']==null?literal(f,s['value']):values[s['source']];")
rep(p,"'divide'=>(x as num)/(y as num),_=>fail('عملية غير مدعومة')","'divide'=>(x as num)/(y as num),'percent'=>(x as num)*(y as num)/100,'round'=>num.parse(x.toStringAsFixed(y.toInt())),_=>fail('عملية غير مدعومة')")
p='lib/advanced_forms_page.dart'
rep(p,"_AdvancedRow(page:p,initial:Map<String,dynamic>.from(row?['values'] as Map? ?? {}))","_AdvancedRow(page:p,initial:Map<String,dynamic>.from(row?['values'] as Map? ?? {}),event:row==null?'create':'update')")
rep(p,"const _AdvancedRow({required this.page,required this.initial});final Map<String,dynamic> page,initial;","const _AdvancedRow({required this.page,required this.initial,required this.event});final Map<String,dynamic> page,initial;final String event;")
rep(p,"RowWorkflow.run(widget.page,values);","RowWorkflow.run(widget.page,values,event:widget.event);")
p='lib/row_workflow_editor.dart'
rep(p,"    const Divider(),pick('طريقة تحقق الشروط'","    pick('حدث التشغيل',RowWorkflow.events,step['event']??'save',(v)=>step['event']=v),\n    const Divider(),pick('طريقة تحقق الشروط'")
rep(p,"if(action=='copy')pick('الحقل المصدر',names,step['source'],(v)=>step['source']=v)else text('القيمة',step,'value')","""if(action=='copy')pick('الحقل المصدر',names,step['source'],(v)=>step['source']=v)
      else ...[
        if(RowWorkflow.arithmetic.contains(action)&&action!='round')SwitchListTile(title:const Text('استخدام حقل رقمي بدلاً من قيمة ثابتة'),value:step['source']!=null,onChanged:(v)=>setState((){if(v){final numeric=widget.fields.entries.where((e)=>e.value['type']=='number');if(numeric.isNotEmpty)step['source']=numeric.first.key;}else{step.remove('source');}})),
        if(RowWorkflow.arithmetic.contains(action)&&step['source']!=null)pick('المعامل من الحقل',{for(final e in widget.fields.entries.where((e)=>e.value['type']=='number'))e.key:e.value['label'] as String},step['source'],(v)=>step['source']=v)
        else text(action=='round'?'عدد المنازل العشرية (٠–٤)':action=='percent'?'النسبة المئوية':'القيمة',step,'value'),
      ]""")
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
for name,s in pending.items():(root/name).write_text(s,encoding='utf-8')
shutil.copyfile(overlay/'test/studio_workflow_events_test.dart',root/'test/studio_workflow_events_test.dart')
print('Studio: field operands, event-specific saves and filtered reporting integrated.')
