"""Apply reviewed Studio additions to the existing manager source, not the ZIP."""
from pathlib import Path
import shutil
import sys
import zlib

project = Path(sys.argv[1]).resolve()
overlay = Path(__file__).resolve().parent

# Phase 4 draft: apply reviewed local source deltas to the exact archive BEFORE
# the existing integration layers; retain all pre-existing Studio patches.
# Every source and output is SHA-256 checked; prepare all writes before mutation.
import base64
import hashlib
import json

_phase4_parts = [
    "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",
]
_phase4_expected = {
    'lib/source_backup_page.dart', 'lib/local_backup_page.dart',
    'lib/local_backup_history.dart', 'lib/module_source.dart',
    'lib/section_control.dart', 'lib/custom_page_contract.dart',
    'lib/custom_page_editor.dart', 'lib/preview_record_page.dart',
    'test/source_backup_entry_test.dart', 'test/phase4_local_tools_test.dart',
    'test/phase4_custom_form_test.dart',
}
def _phase4_digest(raw):
    return hashlib.sha256(raw).hexdigest()

def _phase4_apply():
    edits = {}
    for part in _phase4_parts:
        data = json.loads(zlib.decompress(base64.b64decode(part, validate=True)))
        if set(data) & set(edits):
            raise SystemExit('Duplicate phase 4 source')
        edits.update(data)
    if set(edits) != _phase4_expected:
        raise SystemExit('Incomplete phase 4 draft patch set')
    prepared = {}
    for name, (old_hash, new_hash, changes) in edits.items():
        path = project / name
        raw = path.read_bytes() if path.is_file() else b''
        actual = _phase4_digest(raw) if path.is_file() else None
        if actual != old_hash:
            raise SystemExit('Phase 4 source baseline mismatch: ' + name)
        source = raw.decode('utf-8')
        last = len(source)
        for start, end, replacement in reversed(changes):
            if not (0 <= start <= end <= last):
                raise SystemExit('Invalid phase 4 edit range: ' + name)
            source = source[:start] + replacement + source[end:]
            last = start
        output = source.encode('utf-8')
        if _phase4_digest(output) != new_hash:
            raise SystemExit('Phase 4 output verification failed: ' + name)
        prepared[path] = output
    for path, output in prepared.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(output)
    print('Phase 4 draft: 11 verified source/test changes applied; Flutter checks still required.')

_phase4_apply()

page = project / "lib/advanced_forms_page.dart"
raw = page.read_bytes()
if zlib.crc32(raw) != 0xbb23ad6a:
    raise SystemExit("Unexpected advanced_forms_page.dart baseline; review before patching.")
s = raw.decode("utf-8")

def replace_once(before, after):
    global s
    if s.count(before) != 1:
        raise SystemExit("Missing or ambiguous integration anchor: " + before[:120])
    s = s.replace(before, after, 1)

replace_once("import 'row_workflow.dart';",
             "import 'row_workflow.dart';\nimport 'batch_records.dart';")
replace_once(
    "  Future<void> remove(Map row)async{",
    """  Future<void> batchRecords() async {
    final original = page;
    if (original == null || busy || failed) return;
    final baseline = jsonEncode(original);
    final result = await Navigator.of(context).push<Map<String,dynamic>>(
      MaterialPageRoute(builder: (_) => BatchRecordsPage(page: AdvancedForms.copy(original))));
    if (result == null || !mounted) return;
    final current = page;
    if (current == null || jsonEncode(current) != baseline) {
      notice('تغيرت البيانات أثناء المعاينة. أعد الاختبار قبل الحفظ.');
      return;
    }
    try {
      final next = AdvancedForms.copy(doc);
      final list = AdvancedForms.maps(next['pages']);
      final index = list.indexWhere((p) => p['id'] == current['id']);
      if (index < 0 || result['id'] != current['id']) {
        throw const FormatException('تعذر تحديد الصفحة الأصلية');
      }
      list[index] = result;
      await save(next, backup:true);
    } catch (e) { notice(e); }
  }
  Future<void> remove(Map row)async{""")
replace_once(
    "label:const Text('سجل جديد'))]),for(final link",
    """label:const Text('سجل جديد')),OutlinedButton.icon(
      onPressed:busy||all.isEmpty?null:batchRecords,
      icon:const Icon(Icons.filter_alt_outlined),
      label:const Text('استعلام وتعديل جماعي'))]),for(final link""")

for relative in ("lib/batch_records.dart", "test/batch_records_test.dart"):
    src, dst = overlay / relative, project / relative
    if not src.is_file() or dst.exists():
        raise SystemExit("Missing overlay file or unexpected existing destination: " + relative)

page.write_text(s, encoding="utf-8")
for relative in ("lib/batch_records.dart", "test/batch_records_test.dart"):
    shutil.copyfile(overlay / relative, project / relative)
print("Studio native batch records module integrated; existing source archive preserved.")

# Apply opt-in report improvements only after the original baseline is validated.
import runpy
runpy.run_path(str(overlay / 'print_cells.py'), run_name='__main__')

runpy.run_path(str(overlay / 'phase_one.py'), run_name='__main__')

runpy.run_path(str(overlay / 'native_elements.py'), run_name='__main__')

runpy.run_path(str(overlay / 'native_detail_elements.py'), run_name='__main__')

runpy.run_path(str(overlay / 'phase_one_source.py'), run_name='__main__')

runpy.run_path(str(overlay / 'individual_audit.py'), run_name='__main__')

runpy.run_path(str(overlay / 'studio_remaining.py'), run_name='__main__')

# Phase 4 continuation: atomic multi-field record operations and conditional visibility.
# Applied after all existing overlay patches, without altering the original archive.
def _batch_advanced():
    path=project/'lib/batch_records.dart'
    source=path.read_text(encoding='utf-8')
    def replace(a,b):
        nonlocal source
        if source.count(a)!=1:
            raise SystemExit('Batch continuation anchor mismatch: '+a[:120])
        source=source.replace(a,b,1)
    replace('class BatchRecords {',"""class BatchEdit {
  const BatchEdit(this.field,this.action,this.value);
  final String field,action,value;
}
class BatchRecords {""")
    replace("""      RowWorkflow.matches({'field': field, 'op': op, 'value': raw}, r['values'] as Map, fs)""","""      AdvancedForms.visible(f,r['values'] as Map,AdvancedForms.maps(page['fields'])) &&
      RowWorkflow.matches({'field': field, 'op': op, 'value': raw}, r['values'] as Map, fs)""")
    start=source.index('  static Map<String, dynamic> prepare(')
    end=source.index('\n}\n\nclass BatchRecordsPage',start)
    source=source[:start]+"""  static const numericActions={'add':'إضافة','subtract':'طرح','multiply':'ضرب','divide':'قسمة','percent':'نسبة مئوية','round':'تقريب'};
  static Map<String,String> actionsFor(Map? field)=>{'set':'تعيين قيمة',if(field?['type']=='number')...numericActions};

  static Map<String, dynamic> prepare(
    Map page, {required String filter, required String comparison,
    required String matchValue, required String target, required String action,
    required String value, List<BatchCondition> additional = const [], bool matchAll = true,
    List<BatchEdit> additionalEdits = const []}) {
    final fs=fields(page);
    final allFields=AdvancedForms.maps(page['fields']);
    final edits=[BatchEdit(target,action,value),...additionalEdits];
    if(edits.length>8)throw const FormatException('الحد الأقصى ثمانية إجراءات في الدفعة');
    final operands=<dynamic>[];
    for(final edit in edits){
      final f=fs[edit.field];
      if(f==null||!actionsFor(f).containsKey(edit.action))throw const FormatException('حقل أو إجراء جماعي غير مدعوم');
      final operand=RowWorkflow.literal(f,edit.value);
      if(edit.action=='divide'&&operand==0)throw const FormatException('القسمة على صفر');
      if(edit.action=='round'&&(operand is! num||!operand.isFinite||operand<0||operand>4||operand!=operand.round()))throw const FormatException('عدد المنازل من صفر إلى أربع');
      operands.add(operand);
    }
    // Freeze the selection against original values. Later operations never re-query.
    final selected=query(page,[BatchCondition(filter,comparison,matchValue),...additional],matchAll:matchAll);
    if(selected.isEmpty)throw const FormatException('لا توجد سجلات مطابقة');
    final ids=selected.map((r)=>r['id']).toSet();
    final next=AdvancedForms.copy(page);
    for(final row in AdvancedForms.maps(next['rows'])){
      if(!ids.contains(row['id']))continue;
      final values=Map<String,dynamic>.from(row['values'] as Map);
      try{
        for(var i=0;i<edits.length;i++){
          final edit=edits[i],f=fs[edit.field]!,operand=operands[i];
          if(!AdvancedForms.visible(f,values,allFields))throw const FormatException('الحقل المستهدف مخفي في هذا السجل');
          if(edit.action=='set'){values[edit.field]=operand;continue;}
          final x=values[edit.field];
          if(x is! num||operand is! num||!x.isFinite)throw const FormatException('قيمة حسابية مفقودة أو غير صالحة');
          final result=switch(edit.action){
            'add'=>x+operand,'subtract'=>x-operand,'multiply'=>x*operand,
            'divide'=>x/operand,'percent'=>x*operand/100,
            'round'=>num.parse(x.toStringAsFixed(operand.toInt())),
            _=>throw const FormatException('عملية غير مدعومة'),
          };
          if(!result.isFinite)throw const FormatException('نتيجة غير صالحة');
          values[edit.field]=result;
        }
        // Existing save workflow executes once, on the final row.
        final applied=RowWorkflow.run(page,values,event:'update');
        AdvancedForms.validateRow(page,applied.values);
        row['values']=applied.values;
      }catch(e){throw FormatException('أُلغي التعديل الجماعي بالكامل؛ سجل '+row['id'].toString()+': '+e.toString());}
    }
    AdvancedForms.validatePage(next);
    return next;
  }
"""+source[end:]
    replace('  final additional = <BatchCondition>[];',"""  final additional = <BatchCondition>[];
  final extraEdits=<BatchEdit>[];
  bool visibleField(String key,Map values){
    final f=fields[key];
    return f!=null&&AdvancedForms.visible(f,values,AdvancedForms.maps(widget.page['fields']));
  }""")
    replace('additional: additional, matchAll: matchAll);','additional: additional, matchAll: matchAll,additionalEdits:extraEdits);')
    replace("""    final actions = <String, String>{'set': 'تعيين قيمة', if (fields[target]?['type'] == 'number') ...{
      'add': 'إضافة', 'subtract': 'طرح', 'multiply': 'ضرب', 'divide': 'قسمة'}};""","""    final actions=BatchRecords.actionsFor(fields[target]);""")
    replace("""            TextFormField(initialValue: value, decoration: const InputDecoration(labelText: 'القيمة أو المعامل'),
              onChanged: (v) => change(() => value = v)),""","""            TextFormField(initialValue: value, decoration: InputDecoration(labelText:action=='round'?'عدد المنازل (٠–٤)':action=='percent'?'النسبة المئوية':'القيمة أو المعامل'),
              onChanged: (v) => change(() => value = v)),
            const SizedBox(height:12),
            for(var i=0;i<extraEdits.length;i++)Padding(
              key:ValueKey('batch-edit-'+i.toString()+'-'+extraEdits[i].field),
              padding:const EdgeInsets.only(top:12),
              child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
                Row(children:[
                  Expanded(child:Text('الإجراء '+(i+2).toString())),
                  IconButton(tooltip:'حذف الإجراء',onPressed:()=>change(()=>extraEdits.removeAt(i)),icon:const Icon(Icons.delete_outline)),
                ]),
                select('الحقل',extraEdits[i].field,labels,(v){if(v!=null)change(()=>extraEdits[i]=BatchEdit(v,'set',''));}),
                const SizedBox(height:8),
                select('العملية',extraEdits[i].action,BatchRecords.actionsFor(fields[extraEdits[i].field]),(v){if(v!=null)change(()=>extraEdits[i]=BatchEdit(extraEdits[i].field,v,extraEdits[i].value));}),
                TextFormField(initialValue:extraEdits[i].value,decoration:InputDecoration(labelText:extraEdits[i].action=='round'?'عدد المنازل (٠–٤)':extraEdits[i].action=='percent'?'النسبة المئوية':'القيمة أو المعامل'),
                  onChanged:(v)=>change(()=>extraEdits[i]=BatchEdit(extraEdits[i].field,extraEdits[i].action,v))),
              ])),
            OutlinedButton.icon(onPressed:extraEdits.length>=7?null:()=>change(()=>extraEdits.add(BatchEdit(fields.keys.first,'set',''))),icon:const Icon(Icons.add),label:const Text('إضافة إجراء للدفعة')),
            if(extraEdits.isNotEmpty)const Text('تطبق الإجراءات بالترتيب على السجلات المحددة أولاً؛ أي خطأ يلغي الدفعة بالكامل.'),
""")
    replace("""                for (final entry in labels.entries)
                  Text(entry.value + ': ' + AdvancedForms.display((row['values'] as Map)[entry.key])),""","""                for (final entry in labels.entries)
                  if(visibleField(entry.key,row['values'] as Map))
                    Text(entry.value + ': ' + AdvancedForms.display((row['values'] as Map)[entry.key])),""")
    replace("""              for (final e in (row['values'] as Map).entries.where((e) => labels.containsKey(e.key) && original[row['id']]?[e.key] != e.value))
                Text((labels[e.key] ?? e.key.toString()) + ': ' + AdvancedForms.display(original[row['id']]?[e.key]) + ' ← ' + AdvancedForms.display(e.value)),""","""              for (final e in (row['values'] as Map).entries.where((e) => labels.containsKey(e.key) && original[row['id']]?[e.key] != e.value))
                if(visibleField(e.key,original[row['id']]!)&&visibleField(e.key,row['values'] as Map))
                  Text((labels[e.key] ?? e.key.toString()) + ': ' + AdvancedForms.display(original[row['id']]?[e.key]) + ' ← ' + AdvancedForms.display(e.value))
                else const Text('تغيّر حقل مخفي؛ لا تُعرض قيمته.'),""")
    testpath=project/'test/batch_records_test.dart'
    tests=testpath.read_text(encoding='utf-8')
    anchor='void main() {'
    if tests.count(anchor)!=1:raise SystemExit('Batch tests anchor mismatch')
    tests=tests.replace(anchor,anchor+"""
  test('ordered batch edits freeze the initial selection and apply percent and rounding',(){
    final p=sample();
    final q=BatchRecords.prepare(p,filter:'group',comparison:'eq',matchValue:'أ',
      target:'group',action:'set',value:'ج',
      additionalEdits:const [BatchEdit('grade','percent','50'),BatchEdit('grade','round','0')]);
    expect(q['rows'][0]['values']['group'],'ج');
    expect(q['rows'][0]['values']['grade'],23);
    expect(q['rows'][1]['values']['grade'],49);
    expect(q['rows'][2]['values']['grade'],70);
    expect(q['rows'][0]['values']['secret'],'keep');
    expect(p['rows'][0]['values']['grade'],45);
    expect(p['rows'][0]['values']['group'],'أ');
  });
  test('invalid last edit cancels all previous operations, including earlier rows',(){
    final p=sample();
    expect(()=>BatchRecords.prepare(p,filter:'group',comparison:'eq',matchValue:'أ',
      target:'group',action:'set',value:'ج',
      additionalEdits:const [BatchEdit('grade','add','5')]),throwsFormatException);
    expect(p['rows'][0]['values']['group'],'أ');
    expect(p['rows'][0]['values']['grade'],45);
    expect(p['rows'][1]['values']['grade'],98);
    expect(()=>BatchRecords.prepare(p,filter:'grade',comparison:'present',matchValue:'',
      target:'grade',action:'round',value:'5'),throwsFormatException);
    expect(()=>BatchRecords.prepare(p,filter:'grade',comparison:'present',matchValue:'',
      target:'grade',action:'set',value:'50',
      additionalEdits:List.filled(8,const BatchEdit('grade','add','1'))),throwsFormatException);
  });
""",1)
    path.write_text(source,encoding='utf-8')
    testpath.write_text(tests,encoding='utf-8')
    print('Studio: transactional multi-field batch operations and conditional field visibility.')

_batch_advanced()

# Phase 4 continuation: executable links to existing local administrative forms
# in any native section, with the same persistent workspace and confirmation engine.
def _native_form_controls():
    staged={}
    def rep(name,a,b):
        path=project/name
        source=staged.get(path)
        if source is None:source=path.read_text(encoding='utf-8')
        if source.count(a)!=1:raise SystemExit('Native form control anchor mismatch: '+name+' '+a[:100])
        staged[path]=source.replace(a,b,1)
    p='lib/native_custom_controls.dart'
    rep(p,"  static const key='nativeCustomControls';","""  static const key='nativeCustomControls';
  static const formPrefix='localForm/';
  static String? formId(Object? target){
    if(target is! String||!target.startsWith(formPrefix))return null;
    final id=target.substring(formPrefix.length);
    return RegExp(r'^[a-z][a-z0-9_]{2,79}$').hasMatch(id)?id:null;
  }
  static String formTarget(String id){
    final target=formPrefix+id;
    if(formId(target)==null)throw const FormatException('معرف نموذج محلي غير صالح');
    return target;
  }
  static String routeLabel(Object? target)=>NativeActions.targets[target]??(formId(target)!=null?'نموذج إداري محلي':'وجهة غير متاحة');
  static List<Map<String,dynamic>> steps(Object? raw){
    final routes=Map<String,String>.of(NativeActions.targets);
    if(raw is List&&raw.isNotEmpty&&raw.last is Map){
      final target=(raw.last as Map)['target'];
      if(formId(target)!=null)routes[target as String]='نموذج إداري محلي';
    }
    return NativeActionSequence.read(raw,routes);
  }""")
    rep(p,"final steps=NativeActionSequence.read(c['actions'],NativeActions.targets);","final steps=NativeCustomControls.steps(c['actions']);")
    rep(p,"route:'غير متاح حالياً: '+(NativeActions.targets[route]??route)","route:'غير متاح حالياً: '+NativeCustomControls.routeLabel(route)")
    rep(p,"NativeActions.targets[(r['actions'] as List).last['target']]!","(widget.routes[(r['actions'] as List).last['target']]??NativeCustomControls.routeLabel((r['actions'] as List).last['target']))")
    rep(p,"labelText:'الوظيفة الأصلية النهائية'","labelText:'الوظيفة الأصلية أو النموذج المحلي'")
    rep(p,"أزرار وبطاقات وعناصر قائمة وظيفية داخل معاينة القسم. اسحب لترتيبها أو انسخها مع جميع خصائصها وإجراءاتها.","أزرار وبطاقات وعناصر قائمة ترتبط بالشاشات الأصلية أو بنماذج الإدارة المحلية الفعلية. اسحب لترتيبها أو انسخها مع خصائصها وإجراءاتها.")
    p='lib/appearance_editor.dart'
    rep(p,"import 'native_custom_controls.dart';","import 'native_custom_controls.dart';\nimport 'teacher_form_links.dart' as localForms;")
    rep(p,"    final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>CustomControlEditor(initial:customRows,styles:individual,scope:widget.scope,routes:routes)));","""    try{
      final forms=await localForms.TeacherFormLinks.load();
      for(final page in forms){
        final id=page['id'];
        if(id is String)routes[NativeCustomControls.formTarget(id)]='نموذج إداري: '+page['title'].toString();
      }
    }catch(e){
      if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('تعذر قراءة النماذج المحلية: '+e.toString())));
    }
    if(!mounted)return;
    final next=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>CustomControlEditor(initial:customRows,styles:individual,scope:widget.scope,routes:routes)));""")
    p='lib/native_preview/native_section.dart'
    rep(p,"import '../teacher_form_links.dart';","import '../teacher_form_links.dart';\nimport '../advanced_forms_page.dart' as formWorkspace;")
    rep(p,"""  Future<void> runCustomControl(Map<String,dynamic> row)async{
    final steps=NativeActionSequence.read(row['actions'],NativeActions.targets),target=steps.last['target'] as String;
    final (scope,_)=NativeActions.parse(target);
    if(!NativeActions.enabled(target,settingsFor(scope)))return;
    await NativeActionSequence.run(steps,active:()=>mounted&&NativeActions.enabled(target,settingsFor(scope)),original:null,navigate:openRoute,
      confirm:(text)async=>(await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('تأكيد'),content:Text(text),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('متابعة'))])))==true,
      message:(text)async{await showDialog<void>(context:context,builder:(c)=>AlertDialog(title:const Text('رسالة'),content:Text(text),actions:[FilledButton(onPressed:()=>Navigator.pop(c),child:const Text('متابعة'))]));});
  }""","""  bool customControlBusy=false;
  bool customTargetEnabled(String target){
    if(NativeCustomControls.formId(target)!=null)return true;
    final (scope,_)=NativeActions.parse(target);
    return NativeActions.enabled(target,settingsFor(scope));
  }
  Future<void> runCustomControl(Map<String,dynamic> row)async{
    if(customControlBusy||!mounted)return;
    final steps=NativeCustomControls.steps(row['actions']),target=steps.last['target'] as String;
    if(!customTargetEnabled(target))return;
    bool active(){
      if(!mounted||!customTargetEnabled(target))return false;
      final current=widget.liveCustomControls?.call(widget.scope)??NativeCustomControls.forScope(widget.settings[NativeCustomControls.key],widget.scope);
      return current.any((r)=>r['id']==row['id']&&r['visible']==true&&NativeCustomControls.onScreen(r,widget.scope,widget.toolId)&&NativeCustomControls.steps(r['actions']).last['target']==target);
    }
    setState(()=>customControlBusy=true);
    try{
      String? destination;
      final accepted=await NativeActionSequence.run(steps,active:active,original:null,navigate:(id)=>destination=id,
        confirm:(text)async=>(await showDialog<bool>(context:context,builder:(c)=>AlertDialog(title:const Text('تأكيد'),content:Text(text),actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('متابعة'))])))==true,
        message:(text)async{await showDialog<void>(context:context,builder:(c)=>AlertDialog(title:const Text('رسالة'),content:Text(text),actions:[FilledButton(onPressed:()=>Navigator.pop(c),child:const Text('متابعة'))]));});
      if(!accepted||destination==null||!active())return;
      final id=NativeCustomControls.formId(destination);
      if(id==null){openRoute(destination!);return;}
      final forms=await TeacherFormLinks.load();
      if(!active())return;
      if(!forms.any((p)=>p['id']==id))throw const FormatException('النموذج المرتبط غير موجود؛ عدّل وجهة العنصر.');
      await Navigator.of(context).push(MaterialPageRoute<void>(builder:(_)=>formWorkspace.AdvancedFormsPage(initialPageId:id)));
    }catch(e){if(mounted)ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text(e.toString())));}
    finally{if(mounted)setState(()=>customControlBusy=false);}
  }""")
    rep(p,"""      final (scope,_)=NativeActions.parse(target);
      return NativeElement(id:NativeCustomControls.elementId(widget.scope,r['id'] as String),title:r['label'] as String,child:NativeCustomControls.button(r,NativeActions.enabled(target,settingsFor(scope))?()=>runCustomControl(r):null));""","""      return NativeElement(id:NativeCustomControls.elementId(widget.scope,r['id'] as String),title:r['label'] as String,child:NativeCustomControls.button(r,!customControlBusy&&customTargetEnabled(target)?()=>runCustomControl(r):null));""")
    p='test/native_custom_controls_test.dart'
    rep(p,'void main(){',"""void main(){
 test('custom controls can link a real local workspace ID without pretending it is a native route',(){
   final target=NativeCustomControls.formTarget('page_one');
   final r=<String,dynamic>{'id':'custom_form','label':'فتح النموذج','color':'#176B59','icon':'folder','visible':true,'actions':[{'type':'confirm','text':'متابعة؟'},{'type':'route','target':target}]};
   for(final scope in ['schedule','records','library','lists','questions','khattati','notifications','schoolTools']){
     expect(NativeCustomControls.forScope([r],scope),hasLength(1));
     expect(NativeCustomControls.formId(NativeCustomControls.steps(r['actions']).last['target']),'page_one');
     final copy=NativeCustomControls.duplicate(r,'custom_copy');
     expect(copy['actions'],r['actions']);
     expect(NativeCustomControls.onScreen(copy,scope,null),true);
   }
   for(final invalid in ['localForm/../private','localForm/','localForm/page/extra','localForm/UPPER']){
     expect(NativeCustomControls.formId(invalid),isNull);
     expect(()=>NativeCustomControls.read([{...r,'actions':[{'type':'route','target':invalid}]}]),throwsFormatException);
   }
   expect(()=>NativeCustomControls.steps([{'type':'route','target':target},{'type':'message','text':'بعد الانتقال'}]),throwsFormatException);
 });
""")
    for path,source in staged.items():path.write_text(source,encoding='utf-8')
    print('Studio: executable local form links in custom controls with source lookup and reentrancy guard.')

_native_form_controls()

# Phase 4/5: independently editable real native screen and card surfaces.
# Reuse the established lexical scanner, but preserve all original controls.
def _screen_surfaces():
    import ast, re, collections
    scanner=ast.parse((overlay/'phase_one_source.py').read_text(encoding='utf-8'))
    helpers={'mask','close','scope_for','quote'}
    ns={'re':re,'json':json}
    exec(compile(ast.Module(body=[n for n in scanner.body if isinstance(n,ast.FunctionDef) and n.name in helpers],type_ignores=[]),'screen-scanner','exec'),ns)
    mask,close,scope_for,quote=(ns[k] for k in ('mask','close','scope_for','quote'))
    module=project/'preview_modules/card_settings/lib/native_element.dart'
    dart=module.read_text(encoding='utf-8')
    if 'class NativeScreenSurface ' in dart:raise SystemExit('Duplicate surface module')
    dart+="""

/// Applies a separate visual profile to a real screen or card. The existing
/// child remains mounted; editing a surface never absorbs its inner controls.
class NativeScreenSurface extends StatelessWidget {
  const NativeScreenSurface({super.key,required this.id,required this.title,required this.child,this.screen=true});
  final String id,title;
  final Widget child;
  final bool screen;
  Color? color(Object? raw)=>raw is String&&RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(raw)?Color(0xff000000|int.parse(raw.substring(1),radix:16)):null;
  double? number(Map style,String key)=>(style[key] as num?)?.toDouble();

  @override Widget build(BuildContext context){
    final controller=NativeElementScope.of(context);
    if(controller==null)return child;
    final editor=NativeElement(id:id,title:title,child:const SizedBox.shrink(),longPress:false);
    if(controller.editable)controller.observe(editor);
    final style=controller.style(id);
    final base=Theme.of(context),colors=base.colorScheme;
    // A stable screen-specific layout family, not a single section-wide tint.
    final family=id.codeUnits.fold<int>(0,(a,b)=>a+b)%3;
    final defaultRadius=screen?const [16.0,22.0,12.0][family]:18.0;
    final radius=number(style,'radius')??defaultRadius;
    final accent=color(style['foreground']),background=color(style['background']),border=color(style['border']);
    final shadow=color(style['shadow']),gradientEnd=color(style['gradient']);
    final shape=RoundedRectangleBorder(borderRadius:BorderRadius.circular(radius),side:BorderSide(color:border??colors.outlineVariant,width:number(style,'borderWidth')??1));
    final cardColor=background??(screen?Color.alphaBlend(colors.primary.withValues(alpha:base.brightness==Brightness.dark ? 0.05 : 0.025),colors.surface):null);
    final theme=base.copyWith(
      colorScheme:accent==null?colors:colors.copyWith(primary:accent),
      scaffoldBackgroundColor:screen?background:null,
      iconTheme:base.iconTheme.copyWith(color:accent,size:number(style,'iconSize')),
      cardTheme:base.cardTheme.copyWith(color:cardColor,shape:shape,
        elevation:number(style,'blur')==null?(screen?const [0.0,1.0,0.0][family]:null):(number(style,'blur')!/4).clamp(0,10).toDouble(),
        shadowColor:shadow,margin:number(style,'margin')==null?null:EdgeInsets.all(number(style,'margin')!)),
      inputDecorationTheme:base.inputDecorationTheme.copyWith(border:OutlineInputBorder(borderRadius:BorderRadius.circular(radius))),
      listTileTheme:base.listTileTheme.copyWith(shape:shape,contentPadding:screen?EdgeInsets.symmetric(horizontal:const [12.0,16.0,10.0][family],vertical:const [3.0,5.0,2.0][family]):null),
      appBarTheme:base.appBarTheme.copyWith(backgroundColor:screen?background:null,foregroundColor:accent),
    );
    // Preserve explicit Card semantics and callbacks, but make its own visual
    // overrides take priority over the surrounding screen theme.
    Widget actual=child;
    if(child is Card&&!screen){
      final card=child as Card;
      actual=Card(key:card.key,color:background??card.color,shadowColor:shadow??card.shadowColor,
        surfaceTintColor:card.surfaceTintColor,elevation:number(style,'blur')==null?card.elevation:(number(style,'blur')!/4).clamp(0,10).toDouble(),
        shape:style.containsKey('radius')||border!=null||style.containsKey('borderWidth')?shape:card.shape,
        borderOnForeground:card.borderOnForeground,margin:number(style,'margin')==null?card.margin:EdgeInsets.all(number(style,'margin')!),
        clipBehavior:card.clipBehavior,semanticContainer:card.semanticContainer,child:card.child);
    }
    final font=number(style,'font'),media=MediaQuery.of(context);
    final content=Theme(data:theme,child:MediaQuery(data:font==null?media:media.copyWith(textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:actual));
    final pad=number(style,'padding')??0;
    final angle=(number(style,'angle')??135)*math.pi/180;
    final decoration=BoxDecoration(
      borderRadius:BorderRadius.circular(radius),
      color:gradientEnd==null?background:null,
      gradient:gradientEnd==null?null:LinearGradient(begin:Alignment(math.cos(angle),math.sin(angle)),end:Alignment(-math.cos(angle),-math.sin(angle)),colors:[background??colors.surface,gradientEnd]),
      boxShadow:shadow==null?null:[BoxShadow(color:shadow,blurRadius:number(style,'blur')??8,offset:Offset(0,number(style,'offset')??4))],
    );
    final width=screen?null:number(style,'width'),height=screen?null:number(style,'height');
    return ConstrainedBox(constraints:BoxConstraints(minWidth:width??0,maxWidth:width??double.infinity,minHeight:height??0),child:Stack(fit:StackFit.passthrough,children:[
      if(background!=null||gradientEnd!=null||shadow!=null)Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:decoration))),
      Padding(key:const ValueKey('native-surface-content'),padding:EdgeInsets.all(pad),child:content),
      if(border!=null||controller.editing)Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:BoxDecoration(borderRadius:BorderRadius.circular(radius),border:Border.all(color:border??colors.primary.withValues(alpha:.65),width:number(style,'borderWidth')??1))))),
      if(controller.editing)PositionedDirectional(top:2,end:2,child:Material(color:colors.primaryContainer,borderRadius:BorderRadius.circular(12),child:InkWell(
        key:ValueKey('native-surface-edit-'+id),borderRadius:BorderRadius.circular(12),onTap:()=>editor.edit(context,controller),
        child:Padding(padding:const EdgeInsets.all(6),child:Icon(screen?Icons.dashboard_customize_outlined:Icons.style_outlined,size:16,color:colors.onPrimaryContainer))))),
    ]));
  }
}
"""
    # The existing editor and index share this same model. Do not offer a
    # fixed screen width/height, which would shrink a phone's actual Scaffold.
    anchor="number('width','عرض العنصر (ضمن المساحة المتاحة)',80,600,160),number('height','الحد الأدنى للارتفاع',44,160,48),"
    if dart.count(anchor)!=1:raise SystemExit('Surface dimensions editor changed')
    dart=dart.replace(anchor,"if(!id.contains('/screen/'))...["+anchor[:-1]+"],",1)
    # Do not wrap typed fields such as appBar, preferred size, painting objects
    # or constructor references. Only ordinary Widget expression positions.
    rx=re.compile(r'(?P<position>\breturn\s+|=>\s*|\b(?:child|home):\s*)(?P<isconst>const\s+)?(?P<kind>Scaffold|Card)(?:\.(?:filled|outlined))?\s*\(')
    native_rx=re.compile(r'\bNativeElement\s*\(')
    sites={};rows=[];pending={}
    roots=[project/'lib/native_preview',project/'preview_modules/sajli/lib',project/'preview_modules/library/lib/user']
    for folder in roots:
        for path in sorted(folder.rglob('*.dart')):
            name=path.relative_to(project).as_posix()
            scope=scope_for(name)
            if not scope:continue
            source=path.read_text(encoding='utf-8')
            if not rx.search(source):continue
            masked=mask(source)
            manual=[(m.start(),close(masked,m.end()-1)) for m in native_rx.finditer(masked)]
            seen=collections.Counter();edits=[];counts={'screen':0,'card':0}
            for m in rx.finditer(masked):
                kind=m.group('kind')
                start=m.start('isconst') if m.group('isconst') else m.start('kind')
                end=close(masked,m.end()-1)
                if kind=='Card' and any(a<=start<b for a,b in manual):continue
                # Avoid an explicitly typed Scaffold/Card-returning method.
                prefix=masked[max(0,m.start()-180):m.start()]
                if re.search(r'\b(?:Scaffold|Card)\s+\w+\s*\([^{};]*\)\s*(?:\{\s*)?$',prefix):continue
                role='screen' if kind=='Scaffold' else 'card'
                # Stable source-role IDs; do not derive them from record values.
                # The lexical position is only a duplicate disambiguator.
                signature=re.sub(r'\s+','',source[start:end])
                key=hashlib.sha256((name+'\0'+role+'\0'+signature).encode()).hexdigest()[:16]
                seen[key]+=1
                site='native/'+scope+'/'+role+'/'+key+('/'+str(seen[key]) if seen[key]>1 else '')
                # Extract a source-static Arabic label if present, not a runtime value.
                literal=re.search(r"""(?:title|label)\s*:\s*(?:const\s+)?Text\(\s*(['"])([^'"\n$]{1,60})\1""",source[start:end])
                title=(literal.group(2) if literal else ('تصميم شاشة' if role=='screen' else 'تصميم بطاقة'))+' · '+path.name+':'+str(source.count('\n',0,start)+1)
                if site in sites:raise SystemExit('Duplicate screen site '+site)
                sites[site]=title;counts[role]+=1
                prefix=('const ' if m.group('isconst') else '')+'NativeScreenSurface(id:'+quote(site)+',title:'+quote(title)+',screen:'+str(role=='screen').lower()+',child:'
                edits.extend([(start,prefix),(end,')')])
            if not edits:continue
            for pos,fragment in sorted(edits,key=lambda x:x[0],reverse=True):source=source[:pos]+fragment+source[pos:]
            if "import 'package:madrasati_cards/native_element.dart';" not in source and not re.search(r'^\s*part of\b',source,re.M):
                anchor="import 'package:flutter/material.dart';"
                if source.count(anchor)!=1:raise SystemExit('Missing surface import '+name)
                source=source.replace(anchor,anchor+"\nimport 'package:madrasati_cards/native_element.dart';",1)
            pending[path]=source
            rows.append({'source':name,'scope':scope,**counts})
    if not sites or not any('/screen/' in x for x in sites):raise SystemExit('No original screens found')
    # Add to the existing searchable catalog, never advertise a surface as a
    # redirectable action. A separate audit distinguishes screens and cards.
    cat=project/'lib/native_preview/native_site_catalog.dart'
    contents=cat.read_text(encoding='utf-8')
    anchor='};\nconst nativeRedirectableSites'
    if contents.count(anchor)!=1:raise SystemExit('Surface catalog anchor changed')
    entries=''.join('  '+quote(k)+':'+quote(v)+',\n' for k,v in sorted(sites.items()))
    contents=contents.replace(anchor,entries+anchor,1)
    test=project/'test/native_screen_surfaces_test.dart'
    if test.exists():raise SystemExit('Unexpected screen test')
    test.write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';
import '../lib/native_preview/native_site_catalog.dart';

void main(){
  test('independent surface IDs are indexed but not redirected',(){
    final surfaces=nativeSiteCatalog.keys.where((k)=>k.contains('/screen/')||k.contains('/card/')).toList();
    expect(surfaces,isNotEmpty);
    expect(surfaces.any((k)=>k.contains('/screen/')),true);
    expect(surfaces.any(nativeRedirectableSites.contains),false);
    final c=NativeElementController({},onChanged:(next)=>AppearanceDesign.readElements(next));
    c.setStyle('native/records/screen/one',{'background':'#356BD3','radius':20});
    c.setStyle('native/records/screen/two',{'background':'#168391','radius':12});
    expect(c.style('native/records/screen/one')['background'],'#356BD3');
    expect(c.style('native/records/screen/two')['background'],'#168391');
    c.history(false);expect(c.style('native/records/screen/two'),isEmpty);
    expect(c.style('native/records/screen/one')['radius'],20);
    c.dispose();
  });
  testWidgets('real scaffold and card styles preserve mounted inner field and callback',(t)async{
    final c=NativeElementController({},onChanged:(_){});
    var calls=0;
    const screen='native/records/screen/one',card='native/records/card/one',field='native/records/field/one';
    await t.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:NativeScreenSurface(id:screen,title:'الشاشة',child:Scaffold(body:Center(child:NativeScreenSurface(id:card,title:'بطاقة',screen:false,child:Card(child:Column(mainAxisSize:MainAxisSize.min,children:[
      const NativeElement(id:field,title:'حقل',longPress:false,child:TextField()),
      FilledButton(onPressed:()=>calls++,child:const Text('حفظ')),
    ])))))))));
    await t.enterText(find.byType(TextField),'قيمة أصلية');
    final state=t.state(find.byType(TextField));
    c.setStyle(screen,{'background':'#DDEEFF','radius':20});
    c.setStyle(card,{'background':'#FFFFFF','radius':12,'border':'#356BD3'});
    await t.pumpAndSettle();
    expect(t.state(find.byType(TextField)),same(state));
    expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'قيمة أصلية');
    expect(t.widget<Card>(find.byType(Card).first).color,const Color(0xffFFFFFF));
    await t.tap(find.text('حفظ'));await t.pumpAndSettle();
    expect(calls,1);
    c.toggle();await t.pumpAndSettle();
    expect(find.byKey(const ValueKey('native-surface-edit-'+screen)),findsOneWidget);
    expect(find.byKey(const ValueKey('native-surface-edit-'+card)),findsOneWidget);
    expect(find.byKey(const ValueKey('native-edit-'+field)),findsOneWidget);
    expect(t.takeException(),isNull);
    await t.pumpWidget(const SizedBox.shrink());c.dispose();
  });
}
""",encoding='utf-8')
    module.write_text(dart,encoding='utf-8')
    for path,source in pending.items():path.write_text(source,encoding='utf-8')
    cat.write_text(contents,encoding='utf-8')
    summary={'screens':sum(r['screen'] for r in rows),'cards':sum(r['card'] for r in rows),'files':rows,'limits':['Ordinary Widget expression sites only','No individual visual approval or explicit custom painter redesign implied']}
    (project/'NATIVE-SCREEN-SURFACE-AUDIT.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Studio native surfaces:',summary['screens'],'actual Scaffold sites;',summary['cards'],'actual Card sites.')

_screen_surfaces()

# Phase 4: independently hide and restore registered real controls without
# destroying a form's controller, values, or the native callback.
def _element_visibility():
    p=project/'preview_modules/card_settings/lib/native_element.dart'
    source=p.read_text(encoding='utf-8')
    def rep(a,b):
        nonlocal source
        if source.count(a)!=1:raise SystemExit('Visibility anchor mismatch: '+a[:120])
        source=source.replace(a,b,1)
    rep("      }else if(entry.key=='padding'||entry.key=='borderWidth'){","""      }else if(entry.key=='hidden'){
        if(value is! bool||id.contains('/screen/'))throw const FormatException('لا يمكن إخفاء شاشة كاملة أو استخدام قيمة غير منطقية');
      }else if(entry.key=='padding'||entry.key=='borderWidth'){""")
    rep("..remove('destination')..remove('actions');","..remove('destination')..remove('actions')..remove('hidden');")
    rep("if(existing.containsKey('actions'))'actions':existing['actions']};","if(existing.containsKey('actions'))'actions':existing['actions'],if(existing.containsKey('hidden'))'hidden':existing['hidden']};")
    rep("        group('الألوان',Icons.palette_outlined", """        if(!id.contains('/screen/'))SwitchListTile(
          title:const Text('إظهار العنصر في وضع التشغيل'),
          subtitle:const Text('إخفاء مؤقت مع حفظ قيمه؛ يبقى العنصر متاحاً في وضع التحرير والفهرس. لا تخفِ حقلاً مطلوباً للعملية.'),
          value:draft['hidden']!=true,onChanged:(v)=>update((){if(v){draft.remove('hidden');}else{draft['hidden']=true;}})),
        group('الألوان',Icons.palette_outlined""")
    rep("    return Padding(padding:EdgeInsets.all(margin),child:ConstrainedBox(","    return Visibility(visible:style['hidden']!=true||c.editing,maintainState:true,child:Padding(padding:EdgeInsets.all(margin),child:ConstrainedBox(")
    rep("    ])));\n  }\n}\n\n\n/// Applies", "    ]))));\n  }\n}\n\n\n/// Applies")
    rep("    return ConstrainedBox(constraints:BoxConstraints(minWidth:width??0,maxWidth:width??double.infinity,minHeight:height??0),child:Stack(fit:StackFit.passthrough,children:[","    return Visibility(visible:screen||style['hidden']!=true||controller.editing,maintainState:true,child:ConstrainedBox(constraints:BoxConstraints(minWidth:width??0,maxWidth:width??double.infinity,minHeight:height??0),child:Stack(fit:StackFit.passthrough,children:[")
    rep("    ]));\n  }\n}\n","    ])));\n  }\n}\n")
    a=project/'lib/appearance_design.dart'
    design=a.read_text(encoding='utf-8')
    before="if(e.key.toString().startsWith('native/')&&value is Map&&(value.containsKey('destination')||value.containsKey('actions'))){"
    after="if(e.key.toString().startsWith('native/')&&value is Map&&(value.containsKey('destination')||value.containsKey('actions')||value.containsKey('hidden'))){\n      if(value.containsKey('hidden')&&(value['hidden'] is! bool||e.key.toString().contains('/screen/')))throw const FormatException('إخفاء عنصر غير صالح');"
    if design.count(before)!=1:raise SystemExit('Draft visibility validation anchor')
    design=design.replace(before,after,1)
    before="final visual=clone(value)..remove('destination')..remove('actions');"
    if design.count(before)!=1:raise SystemExit('Draft visibility properties anchor')
    design=design.replace(before,"final visual=clone(value)..remove('destination')..remove('actions')..remove('hidden');",1)
    t=project/'test/native_element_visibility_test.dart'
    t.write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';

void main(){
 test('hidden overrides validate, survive history, and never copy implicitly',(){
   const id='native/records/field/one';
   final c=NativeElementController({},onChanged:(v)=>AppearanceDesign.readElements(v));
   c.setStyle(id,{'hidden':true,'radius':16});
   expect(c.style(id)['hidden'],true);
   expect(AppearanceDesign.readElements(c.snapshot)[id]['hidden'],true);
   c.copyVisual(c.style(id));
   expect(c.pasteVisual({}).containsKey('hidden'),false);
   expect(c.pasteVisual({'hidden':true})['hidden'],true);
   expect(()=>c.setStyle(id,{'hidden':'true'}),throwsFormatException);
   expect(()=>c.setStyle('native/records/screen/one',{'hidden':true}),throwsFormatException);
   c.history(false);expect(c.style(id),isEmpty);
   c.history(true);expect(c.style(id)['hidden'],true);
   c.dispose();
 });
 testWidgets('hiding and restoring a real native field retains its state and entered value',(t)async{
   const id='native/records/field/one';
   final c=NativeElementController({},onChanged:(_){});
   await t.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(id:id,title:'حقل',longPress:false,child:TextFormField(initialValue:'الأصل')))))));
   final field=find.byType(TextFormField);
   await t.enterText(field,'قيمة أصلية');
   final state=t.state(field);
   c.setStyle(id,{'hidden':true});await t.pumpAndSettle();
   expect(field,findsNothing);
   expect(t.state(find.byType(TextFormField,skipOffstage:false)),same(state));
   c.toggle();await t.pumpAndSettle();
   expect(field,findsOneWidget);
   expect(find.byKey(const ValueKey('native-edit-'+id)),findsOneWidget);
   c.setStyle(id,{});c.toggle();await t.pumpAndSettle();
   expect(t.state(field),same(state));
   expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'قيمة أصلية');
   await t.pumpWidget(const SizedBox.shrink());c.dispose();
 });
}
""",encoding='utf-8')
    p.write_text(source,encoding='utf-8')
    a.write_text(design,encoding='utf-8')
    report=project/'build/studio-visual-audit/native-surface-inventory.json'
    report.parent.mkdir(parents=True,exist_ok=True)
    shutil.copyfile(project/'NATIVE-SCREEN-SURFACE-AUDIT.json',report)
    print('Studio: independent native visibility with mounted field preservation and exported surface inventory.')

_element_visibility()

# Real native sibling layout ordering and drawing surfaces. Fixed structural
# widgets retain their positions; never move a field into a different parent.
def _native_layout_order():
    import ast,re,collections
    tree=ast.parse((overlay/'phase_one_source.py').read_text(encoding='utf-8'))
    ns={'re':re,'json':json}
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'mask','close','scope_for','quote'}],type_ignores=[]),'layout-scanner','exec'),ns)
    mask,close,scope_for,quote=(ns[k] for k in ('mask','close','scope_for','quote'))
    module=project/'preview_modules/card_settings/lib/native_element.dart'
    dart=module.read_text(encoding='utf-8')
    def rep(a,b):
        nonlocal dart
        if dart.count(a)!=1:raise SystemExit('Layout anchor mismatch: '+a[:100])
        dart=dart.replace(a,b,1)
    rep("      }else if(entry.key=='hidden'){","""      }else if(entry.key=='order'){
        if(value is! int||value< -100||value>100||id.contains('/screen/'))throw const FormatException('ترتيب غير صالح');
      }else if(entry.key=='hidden'){""")
    rep("..remove('destination')..remove('actions')..remove('hidden');","..remove('destination')..remove('actions')..remove('hidden')..remove('order');")
    rep("if(existing.containsKey('hidden'))'hidden':existing['hidden']};","if(existing.containsKey('hidden'))'hidden':existing['hidden'],if(existing.containsKey('order'))'order':existing['order']};")
    rep("        if(!id.contains('/screen/'))SwitchListTile(","""        if(!id.contains('/screen/'))...[
          number('order','أولوية الترتيب بين العناصر المتجاورة',-100,100,0),
          const Text('الرقم الأصغر يظهر أولاً داخل المجموعة المتجاورة القابلة للترتيب. لا ينقل العنصر خارج النموذج الأصلي.'),
        ],
        if(!id.contains('/screen/'))SwitchListTile(""")
    dart+="""

/// Order contiguous, uniquely registered siblings without moving other layout
/// children (Expanded, separators, headings, validation messages) or records.
class NativeSiblingOrder{
  static String? id(Widget w)=>w is NativeElement?w.id:w is NativeScreenSurface&&!w.screen?w.id:null;
  static List<Widget> arrange(List<Widget> children,NativeElementController? controller){
    if(controller==null)return children;
    final counts=<String,int>{};
    for(final w in children){final k=id(w);if(k!=null)counts[k]=(counts[k]??0)+1;}
    bool eligible(Widget w){final k=id(w);return k!=null&&counts[k]==1;}
    final out=<Widget>[];
    for(var start=0;start<children.length;){
      if(!eligible(children[start])){out.add(children[start++]);continue;}
      var end=start+1;
      while(end<children.length&&eligible(children[end])){end++;}
      final run=<({Widget child,int index,int order})>[
        for(var i=start;i<end;i++)(child:children[i],index:i,order:(controller.style(id(children[i])!)['order'] as int?)??0)
      ];
      run.sort((a,b){final c=a.order.compareTo(b.order);return c==0?a.index.compareTo(b.index):c;});
      for(final entry in run){
        out.add(KeyedSubtree(key:ValueKey('native-sibling-'+id(entry.child)!),child:entry.child));
      }
      start=end;
    }
    return out;
  }
}

class NativeOrderedColumn extends StatelessWidget {
  const NativeOrderedColumn({super.key,this.mainAxisAlignment=MainAxisAlignment.start,this.mainAxisSize=MainAxisSize.max,this.crossAxisAlignment=CrossAxisAlignment.center,this.textDirection,this.verticalDirection=VerticalDirection.down,this.textBaseline,this.spacing=0,this.children=const <Widget>[]});
  final MainAxisAlignment mainAxisAlignment;
  final MainAxisSize mainAxisSize;
  final CrossAxisAlignment crossAxisAlignment;
  final TextDirection? textDirection;
  final VerticalDirection verticalDirection;
  final TextBaseline? textBaseline;
  final double spacing;
  final List<Widget> children;
  @override Widget build(BuildContext context)=>Column(mainAxisAlignment:mainAxisAlignment,mainAxisSize:mainAxisSize,crossAxisAlignment:crossAxisAlignment,textDirection:textDirection,verticalDirection:verticalDirection,textBaseline:textBaseline,spacing:spacing,children:NativeSiblingOrder.arrange(children,NativeElementScope.of(context)));
}
class NativeOrderedRow extends StatelessWidget {
  const NativeOrderedRow({super.key,this.mainAxisAlignment=MainAxisAlignment.start,this.mainAxisSize=MainAxisSize.max,this.crossAxisAlignment=CrossAxisAlignment.center,this.textDirection,this.verticalDirection=VerticalDirection.down,this.textBaseline,this.spacing=0,this.children=const <Widget>[]});
  final MainAxisAlignment mainAxisAlignment;
  final MainAxisSize mainAxisSize;
  final CrossAxisAlignment crossAxisAlignment;
  final TextDirection? textDirection;
  final VerticalDirection verticalDirection;
  final TextBaseline? textBaseline;
  final double spacing;
  final List<Widget> children;
  @override Widget build(BuildContext context)=>Row(mainAxisAlignment:mainAxisAlignment,mainAxisSize:mainAxisSize,crossAxisAlignment:crossAxisAlignment,textDirection:textDirection,verticalDirection:verticalDirection,textBaseline:textBaseline,spacing:spacing,children:NativeSiblingOrder.arrange(children,NativeElementScope.of(context)));
}
class NativeOrderedWrap extends StatelessWidget {
  const NativeOrderedWrap({super.key,this.direction=Axis.horizontal,this.alignment=WrapAlignment.start,this.spacing=0,this.runAlignment=WrapAlignment.start,this.runSpacing=0,this.crossAxisAlignment=WrapCrossAlignment.start,this.textDirection,this.verticalDirection=VerticalDirection.down,this.clipBehavior=Clip.none,this.children=const <Widget>[]});
  final Axis direction;
  final WrapAlignment alignment,runAlignment;
  final double spacing,runSpacing;
  final WrapCrossAlignment crossAxisAlignment;
  final TextDirection? textDirection;
  final VerticalDirection verticalDirection;
  final Clip clipBehavior;
  final List<Widget> children;
  @override Widget build(BuildContext context)=>Wrap(direction:direction,alignment:alignment,spacing:spacing,runAlignment:runAlignment,runSpacing:runSpacing,crossAxisAlignment:crossAxisAlignment,textDirection:textDirection,verticalDirection:verticalDirection,clipBehavior:clipBehavior,children:NativeSiblingOrder.arrange(children,NativeElementScope.of(context)));
}
"""
    design_path=project/'lib/appearance_design.dart'
    design=design_path.read_text(encoding='utf-8')
    anchor="||value.containsKey('hidden'))){"
    assert design.count(anchor)==1,'Layout draft validation changed'
    design=design.replace(anchor,"||value.containsKey('hidden')||value.containsKey('order'))){\n      if(value.containsKey('order')&&(value['order'] is! int||value['order']< -100||value['order']>100||e.key.toString().contains('/screen/')))throw const FormatException('ترتيب غير صالح');",1)
    anchor="..remove('destination')..remove('actions')..remove('hidden');"
    assert design.count(anchor)==1,'Layout draft property extraction changed'
    design=design.replace(anchor,"..remove('destination')..remove('actions')..remove('hidden')..remove('order');",1)
    # Only wrap plain expression positions and avoid touching typed constructor
    # references. Existing screen/controller registration remains unchanged.
    draw=re.compile(r'(?P<prefix>\breturn\s+|=>\s*|\b(?:child|body):\s*)(?P<const>const\s+)?(?P<kind>CustomPaint)\s*\(')
    layout=re.compile(r'(?P<prefix>\breturn\s+|=>\s*|\b(?:child|body|home):\s*)(?:const\s+)?(?P<kind>Column|Row|Wrap)\s*\(')
    inner=re.compile(r'\b(?:NativeElement|NativeScreenSurface)\s*\(')
    roots=[project/'lib/native_preview',project/'preview_modules/sajli/lib',project/'preview_modules/library/lib/user']
    sites={};report=[];pending={}
    for folder in roots:
        for p in sorted(folder.rglob('*.dart')):
            name=p.relative_to(project).as_posix()
            scope=scope_for(name)
            if not scope:continue
            source=p.read_text(encoding='utf-8');masked=mask(source);edits=[];seen=collections.Counter()
            draws=0;layouts=0
            for m in draw.finditer(masked):
                start=m.start('const') if m.group('const') else m.start('kind')
                end=close(masked,m.end()-1)
                prior=masked[max(0,m.start()-180):m.start()]
                if re.search(r'\bCustomPaint\s+\w+\s*\([^{};]*\)\s*(?:\{\s*)?$',prior):continue
                key=hashlib.sha256((name+'\0'+re.sub(r'\s+','',source[start:end])).encode()).hexdigest()[:16]
                seen[key]+=1
                site='native/'+scope+'/drawing/'+key+('/'+str(seen[key]) if seen[key]>1 else '')
                title='سطح الرسم الأصلي · '+p.name+':'+str(source.count('\n',0,start)+1)
                sites[site]=title
                prefix=('const ' if m.group('const') else '')+'NativeScreenSurface(id:'+quote(site)+',title:'+quote(title)+',screen:false,child:'
                edits.extend([(start,start,prefix),(end,end,')')]);draws+=1
            for m in layout.finditer(masked):
                start=m.start('kind');end=close(masked,m.end()-1)
                prior=masked[max(0,m.start()-180):m.start()]
                if re.search(r'\b(?:Column|Row|Wrap)\s+\w+\s*\([^{};]*\)\s*(?:\{\s*)?$',prior):continue
                # Only replace containers having registered descendants.
                if not inner.search(masked[m.end():end]):continue
                edits.append((start,m.end('kind'),'NativeOrdered'+m.group('kind')));layouts+=1
            if not edits:continue
            for a,b,fragment in sorted(edits,key=lambda x:x[0],reverse=True):source=source[:a]+fragment+source[b:]
            if "import 'package:madrasati_cards/native_element.dart';" not in source and not re.search(r'^\s*part of\b',source,re.M):
                anchor="import 'package:flutter/material.dart';"
                if source.count(anchor)!=1:raise SystemExit('Layout import '+name)
                source=source.replace(anchor,anchor+"\nimport 'package:madrasati_cards/native_element.dart';",1)
            pending[p]=source;report.append({'source':name,'scope':scope,'layouts':layouts,'drawings':draws})
    cat=project/'lib/native_preview/native_site_catalog.dart'
    source=cat.read_text(encoding='utf-8')
    anchor='};\nconst nativeRedirectableSites'
    assert source.count(anchor)==1
    source=source.replace(anchor,''.join('  '+quote(k)+':'+quote(v)+',\n' for k,v in sorted(sites.items()))+anchor,1)
    t=project/'test/native_sibling_order_test.dart'
    t.write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';
void main(){
 test('stable order preserves separators, duplicates, and original callbacks',(){
   final c=NativeElementController({},onChanged:(v)=>AppearanceDesign.readElements(v));
   const a='native/records/a',b='native/records/b',d='native/records/d';
   const one=NativeElement(id:a,title:'الأول',child:Text('أ'));
   const two=NativeElement(id:b,title:'الثاني',child:Text('ب'));
   const dup=NativeElement(id:d,title:'مكرر',child:Text('د'));
   const separator=SizedBox(height:1);
   c.setStyle(b,{'order':-5});
   final out=NativeSiblingOrder.arrange([one,two,separator,dup,dup],c);
   expect((out[0] as KeyedSubtree).child,same(two));
   expect((out[1] as KeyedSubtree).child,same(one));
   expect(out[2],same(separator));expect(out[3],same(dup));expect(out[4],same(dup));
   expect(()=>c.setStyle(a,{'order':101}),throwsFormatException);
   c.copyVisual(c.style(b));expect(c.pasteVisual({}).containsKey('order'),false);
   c.dispose();
 });
 testWidgets('reorder actual fields without replacing entered text or State',(t)async{
   final c=NativeElementController({},onChanged:(_){});
   const a='native/records/a',b='native/records/b';
   await t.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:NativeOrderedColumn(children:[
     NativeElement(id:a,title:'الأول',longPress:false,child:TextFormField(key:const ValueKey('a'),initialValue:'أ')),
     NativeElement(id:b,title:'الثاني',longPress:false,child:TextFormField(key:const ValueKey('b'),initialValue:'ب')),
   ])))));
   final first=find.byKey(const ValueKey('a')),second=find.byKey(const ValueKey('b'));
   await t.enterText(first,'قيمة لم تحفظ');
   final state=t.state(first);
   expect(t.getTopLeft(first).dy,lessThan(t.getTopLeft(second).dy));
   c.setStyle(b,{'order':-1});await t.pumpAndSettle();
   expect(t.getTopLeft(second).dy,lessThan(t.getTopLeft(first).dy));
   expect(t.state(first),same(state));
   expect(t.widget<EditableText>(find.descendant(of:first,matching:find.byType(EditableText))).controller.text,'قيمة لم تحفظ');
   c.history(false);await t.pumpAndSettle();
   expect(t.state(first),same(state));expect(t.getTopLeft(first).dy,lessThan(t.getTopLeft(second).dy));
   expect(t.takeException(),isNull);
   await t.pumpWidget(const SizedBox.shrink());c.dispose();
 });
}
""",encoding='utf-8')
    module.write_text(dart,encoding='utf-8')
    design_path.write_text(design,encoding='utf-8')
    cat.write_text(source,encoding='utf-8')
    for p,s in pending.items():p.write_text(s,encoding='utf-8')
    summary={'layouts':sum(r['layouts'] for r in report),'drawings':sum(r['drawings'] for r in report),'files':report,'limits':['Only contiguous unique registered siblings; no unrestricted cross-parent positioning','Drawing surface controls do not rewrite painter algorithms']}
    path=project/'build/studio-visual-audit/native-layout-inventory.json'
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    print('Studio layout:',summary['layouts'],'source layouts;',summary['drawings'],'drawing surfaces.')

_native_layout_order()


# Fix state retention when a decoration is inserted before an existing
# control: Flutter must reconcile the original keyed child, not replace it.
def _keep_native_content_key():
    p=project/'preview_modules/card_settings/lib/native_element.dart'
    source=p.read_text(encoding='utf-8')
    anchor='      GestureDetector(behavior:HitTestBehavior.deferToChild,onLongPress:'
    if source.count(anchor)!=1:raise SystemExit('Original control content key anchor changed')
    source=source.replace(anchor,"      GestureDetector(key:const ValueKey('native-original-content'),behavior:HitTestBehavior.deferToChild,onLongPress:",1)
    p.write_text(source,encoding='utf-8')
_keep_native_content_key()

# Verify actual original SQLite values, not merely table row counts, in both
# the offline integration tool and the Android copy-migration bridge.
def _migration_integrity():
    p=project/'tools/module_migrations.py'
    source=p.read_text(encoding='utf-8')
    def rep(a,b):
        nonlocal source
        if source.count(a)!=1:raise SystemExit('Migration integrity anchor: '+a[:100])
        source=source.replace(a,b,1)
    rep("            before=counts()\n            for step,sql in zip(plan['steps'],ops):","""            import hashlib, struct
            def fingerprint(table, columns):
                # A commutative 256-bit sum of typed row SHA-256 digests
                # preserves multiplicity and is independent of query order.
                mask=(1<<256)-1
                total=0
                projection=','.join(ident(column) for column in columns)
                for row in db.execute('SELECT '+projection+' FROM '+ident(table)):
                    h=hashlib.sha256()
                    for value in row:
                        if value is None: tag,raw=b'N',b''
                        elif isinstance(value,int): tag,raw=b'I',str(value).encode('ascii')
                        elif isinstance(value,float): tag,raw=b'R',struct.pack('>d',value)
                        elif isinstance(value,str): tag,raw=b'T',value.encode('utf-8')
                        elif isinstance(value,bytes): tag,raw=b'B',value
                        else: raise ValueError('unsupported SQLite value')
                        h.update(tag); h.update(len(raw).to_bytes(8,'big')); h.update(raw)
                    total=(total+int.from_bytes(h.digest(),'big'))&mask
                return total
            before=counts()
            original_columns={name:[r[1] for r in db.execute('PRAGMA table_info('+ident(name)+')')] for name in before}
            if any(not columns for columns in original_columns.values()): raise ValueError('table without supported columns')
            original_digests={name:fingerprint(name,columns) for name,columns in original_columns.items()}
            current_columns={name:list(columns) for name,columns in original_columns.items()}
            for step,sql in zip(plan['steps'],ops):""")
    rep("                db.execute(sql)\n            after=counts()","""                db.execute(sql)
                if step['op']=='renameColumn' and step['table'] in current_columns:
                    current_columns[step['table']]=[step['to'] if col==step['from'] else col for col in current_columns[step['table']]]
            after=counts()""")
    rep("            if any(after.get(k)!=v for k,v in before.items()): raise ValueError('existing row counts changed')","""            if any(after.get(k)!=v for k,v in before.items()): raise ValueError('existing row counts changed')
            if any(fingerprint(name,current_columns[name])!=digest for name,digest in original_digests.items()):
                raise ValueError('existing SQLite values changed; migration rolled back')""")
    kotlin=project/'tools/ModuleMigrationBridge.kt'
    k=kotlin.read_text(encoding='utf-8')
    def kr(a,b):
        nonlocal k
        if k.count(a)!=1:raise SystemExit('Android migration integrity anchor: '+a[:100])
        k=k.replace(a,b,1)
    kr("                            val before=counts()\n                            sql.forEachIndexed { index, statement ->","""                            fun fingerprint(tableName:String, columns:List<String>):java.math.BigInteger {
                                require(columns.isNotEmpty()) { "Table without supported columns" }
                                val projection=columns.joinToString(",") { ident(it) }
                                val modulus=java.math.BigInteger.ONE.shiftLeft(256)
                                var total=java.math.BigInteger.ZERO
                                db.rawQuery("SELECT "+projection+" FROM "+ident(tableName),null).use { c ->
                                    while(c.moveToNext()){
                                        val hash=java.security.MessageDigest.getInstance("SHA-256")
                                        for(i in 0 until c.columnCount){
                                            val type=c.getType(i)
                                            val bytes=when(type){
                                                android.database.Cursor.FIELD_TYPE_NULL -> byteArrayOf()
                                                android.database.Cursor.FIELD_TYPE_INTEGER -> c.getLong(i).toString().toByteArray(Charsets.US_ASCII)
                                                android.database.Cursor.FIELD_TYPE_FLOAT -> java.nio.ByteBuffer.allocate(8).putDouble(c.getDouble(i)).array()
                                                android.database.Cursor.FIELD_TYPE_STRING -> c.getString(i).toByteArray(Charsets.UTF_8)
                                                android.database.Cursor.FIELD_TYPE_BLOB -> c.getBlob(i)
                                                else -> error("Unsupported SQLite value")
                                            }
                                            hash.update(type.toByte())
                                            hash.update(java.nio.ByteBuffer.allocate(8).putLong(bytes.size.toLong()).array())
                                            hash.update(bytes)
                                        }
                                        total=total.add(java.math.BigInteger(1,hash.digest())).mod(modulus)
                                    }
                                }
                                return total
                            }
                            val before=counts()
                            val currentColumns=mutableMapOf<String,List<String>>()
                            for(name in before.keys){
                                val columns=mutableListOf<String>()
                                db.rawQuery("PRAGMA table_info("+ident(name)+")",null).use { c ->
                                    while(c.moveToNext())columns.add(c.getString(1))
                                }
                                currentColumns[name]=columns
                            }
                            val originalDigests=currentColumns.mapValues { (name,columns) -> fingerprint(name,columns) }
                            sql.forEachIndexed { index, statement ->""")
    kr("                                db.execSQL(statement)\n                            }\n                            val after=counts()","""                                db.execSQL(statement)
                                if(step["op"]=="renameColumn"){
                                    val name=step["table"] as String
                                    val columns=currentColumns[name]
                                    if(columns!=null)currentColumns[name]=columns.map { if(it==step["from"]) step["to"] as String else it }
                                }
                            }
                            val after=counts()""")
    kr('                            require(before.all { (name,count) -> after[name]==count }) { "Existing table row counts changed" }','''                            require(before.all { (name,count) -> after[name]==count }) { "Existing table row counts changed" }
                            require(originalDigests.all { (name,digest) -> fingerprint(name,currentColumns.getValue(name))==digest }) { "Existing SQLite values changed; migration rolled back" }''')
    testpath=project/'tools/test_module_tools.py'
    tests=testpath.read_text(encoding='utf-8')
    anchor="if __name__=='__main__':unittest.main()"
    if tests.count(anchor)!=1:raise SystemExit('Migration integrity test anchor changed')
    tests=tests.replace(anchor,""" def test_migration_retains_typed_original_values_and_rename_chain(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d); db=p/'source.db'
   with sqlite3.connect(db) as c:
    c.execute('CREATE TABLE samples(id INTEGER PRIMARY KEY, value, note TEXT)')
    original=[(1,None,'عربي'),(2,42,'نص'),(3,3.25,''),(4,sqlite3.Binary(b'\\x00\\xff'),'ملف'),(5,'42','نص')]
    c.executemany('INSERT INTO samples VALUES(?,?,?)',original)
    c.execute('PRAGMA user_version=1')
   migrate(db,{'from':1,'to':2,'steps':[{'op':'renameColumn','table':'samples','from':'value','to':'first_value'},{'op':'renameColumn','table':'samples','from':'first_value','to':'new_value'},{'op':'addColumn','table':'samples','column':'extra','type':'TEXT'}]},p/'before.db')
   with sqlite3.connect(db) as c:
    self.assertEqual(c.execute('SELECT id,new_value,note FROM samples ORDER BY id').fetchall(),original)
    self.assertEqual(c.execute('PRAGMA user_version').fetchone()[0],2)
   with sqlite3.connect(p/'before.db') as c:
    self.assertEqual(c.execute('SELECT id,value,note FROM samples ORDER BY id').fetchall(),original)
"""+anchor,1)
    p.write_text(source,encoding='utf-8')
    kotlin.write_text(k,encoding='utf-8')
    testpath.write_text(tests,encoding='utf-8')
    print('Studio: typed row-value fingerprints before/after SQLite migration, including rename chains.')
_migration_integrity()

# Free print editor: exact exporter geometry, reversible drag and resize,
# one history entry per gesture, preserving actual source-linked blocks.
def _print_canvas_editing():
    geometry=project/'lib/print_canvas_geometry.dart'
    geometry.write_text("""/// Normalized geometry shared by the editor and its existing exporters.
/// Coordinates are percentages of the printable area, not device pixels.
class PrintCanvasGeometry {
  static Map<String,int> drag(Map original,{required double dx,required double dy,required double width,required double height,required bool resize,required bool snap}){
    if(!dx.isFinite||!dy.isFinite||!width.isFinite||!height.isFinite||width<=0||height<=0)throw const FormatException('قياسات غير صالحة');
    final x=original['x'] as int,y=original['y'] as int,w=original['w'] as int,h=original['h'] as int;
    if(x<0||y<0||w<10||h<15||x+w>100||y+h>100)throw const FormatException('عنصر خارج مساحة الطباعة');
    int fit(double value,int min,int max){
      final n=snap?(value/5).round()*5:value.round();
      return n.clamp(min,max).toInt();
    }
    return resize
      ?{'x':x,'y':y,'w':fit(w+dx*100/width,10,100-x),'h':fit(h+dy*100/height,15,100-y)}
      :{'x':fit(x+dx*100/width,0,100-w),'y':fit(y+dy*100/height,0,100-h),'w':w,'h':h};
  }
}
""",encoding='utf-8')
    path=project/'lib/print_template_page.dart'
    source=path.read_text(encoding='utf-8')
    def rep(a,b):
        nonlocal source
        if source.count(a)!=1:raise SystemExit('Print editing anchor mismatch: '+a[:100])
        source=source.replace(a,b,1)
    rep("import 'print_media.dart';","import 'print_media.dart';\nimport 'print_canvas_geometry.dart';\nimport 'dart:convert' as canvasJson;")
    rep("  double? dragX,dragY;","""  final canvasUndo=<List<dynamic>>[],canvasRedo=<List<dynamic>>[];
  Map<String,dynamic>? gestureStart;
  int gestureIndex=-1;
  double gestureDx=0,gestureDy=0;
  bool gestureResize=false;
  List<dynamic> canvasSnapshot()=>AdvancedForms.copy({'items':t['canvas']??[]})['items'] as List;
  void canvasHistory(bool forward){
    if(gestureStart!=null)return;
    final from=forward?canvasRedo:canvasUndo,to=forward?canvasUndo:canvasRedo;
    if(from.isEmpty)return;
    final before=canvasSnapshot(),next=from.removeLast();
    to.add(before);
    setState((){t['canvas']=next;selected=-1;});
    if(live)_schedule();
  }
  void beginGesture(int index,bool resize){
    if(gestureStart!=null||index<0||index>=blocks.length)return;
    final b=blocks[index];
    gestureStart={for(final k in ['x','y','w','h'])k:b[k]};
    gestureIndex=index;gestureDx=0;gestureDy=0;gestureResize=resize;
    if(selected!=index)setState(()=>selected=index);
  }
  void updateGesture(int index,DragUpdateDetails delta,double width,double height){
    if(gestureStart==null||gestureIndex!=index||index>=blocks.length||width<=0||height<=0)return;
    gestureDx+=delta.delta.dx;gestureDy+=delta.delta.dy;
    final next=PrintCanvasGeometry.drag(gestureStart!,dx:gestureDx,dy:gestureDy,width:width,height:height,resize:gestureResize,snap:false);
    setState(()=>blocks[index].addAll(next));
  }
  void endGesture(int index,double width,double height,{bool cancel=false}){
    final start=gestureStart;
    if(start==null||gestureIndex!=index)return;
    final dx=gestureDx,dy=gestureDy,resize=gestureResize;
    gestureStart=null;gestureIndex=-1;gestureDx=0;gestureDy=0;
    if(index>=blocks.length)return;
    final b=blocks[index];
    if(cancel||width<=0||height<=0){setState(()=>b.addAll(start));return;}
    final next=PrintCanvasGeometry.drag(start,dx:dx,dy:dy,width:width,height:height,resize:resize,snap:t['canvasSnap']==true);
    b.addAll(start);
    _edit(()=>b.addAll(next));
  }""")
    rep("""    setState(action);
    if(live)_schedule();""","""    final before=canvasSnapshot();
    setState(action);
    final after=canvasSnapshot();
    if(canvasJson.jsonEncode(before)!=canvasJson.jsonEncode(after)){
      canvasUndo.add(before);if(canvasUndo.length>60)canvasUndo.removeAt(0);canvasRedo.clear();
    }
    if(live)_schedule();""")
    # Preserve gesture behavior inside the original Stack and use the same
    # normalized geometry consumed by PDF, Word and Excel.
    start=source.index('              onPanStart:(_){final b=blocks[i];dragX=')
    end=source.index('\n            ),\n          ),',start)
    if end-start>3500:raise SystemExit('Unexpected print gesture source')
    source=source[:start]+"""              onPanStart:(_)=>beginGesture(i,false),
              onPanEnd:(_)=>endGesture(i,width,height),
              onPanCancel:()=>endGesture(i,width,height,cancel:true),
              onPanUpdate:(d)=>updateGesture(i,d,width,height),
              child:Container(
                decoration:BoxDecoration(color:Theme.of(context).colorScheme.secondaryContainer,border:Border.all(color:selected==i?Theme.of(context).colorScheme.primary:Theme.of(context).colorScheme.outline,width:selected==i?2:1)),
                child:Stack(fit:StackFit.expand,children:[
                  Center(child:blockPreview(blocks[i])),
                  if(selected==i)Positioned(right:0,bottom:0,child:Semantics(label:'اسحب لتغيير حجم العنصر',child:GestureDetector(
                    key:ValueKey('print-resize-$i'),behavior:HitTestBehavior.opaque,
                    onPanStart:(_)=>beginGesture(i,true),
                    onPanUpdate:(d)=>updateGesture(i,d,width,height),
                    onPanEnd:(_)=>endGesture(i,width,height),
                    onPanCancel:()=>endGesture(i,width,height,cancel:true),
                    child:Container(width:20,height:20,decoration:BoxDecoration(color:Theme.of(context).colorScheme.primary,borderRadius:const BorderRadius.only(topLeft:Radius.circular(5))),child:Icon(Icons.open_in_full,size:13,color:Theme.of(context).colorScheme.onPrimary)),
                  ))),
                ]),
              ),"""+source[end:]
    rep("      flag('canvasSnap','محاذاة على شبكة ٥٪'),","""      Wrap(spacing:6,runSpacing:6,children:[
        OutlinedButton.icon(onPressed:canvasUndo.isEmpty||gestureStart!=null?null:()=>canvasHistory(false),icon:const Icon(Icons.undo),label:const Text('تراجع التصميم')),
        OutlinedButton.icon(onPressed:canvasRedo.isEmpty||gestureStart!=null?null:()=>canvasHistory(true),icon:const Icon(Icons.redo),label:const Text('إعادة التصميم')),
      ]),
      const Text('اضغط العنصر لتحديده، اسحبه لتغيير موضعه، أو اسحب المربع في زاويته السفلى لتغيير حجمه. كل حركة قابلة للتراجع.'),
      flag('canvasSnap','محاذاة على شبكة ٥٪'),""")
    # Positioning history is independent of paper settings and the original
    # record values. Clear it if the complete template is reset.
    rep("t=AdvancedForms.copy(PrintTemplate.defaults);selected=-1;revision++;","t=AdvancedForms.copy(PrintTemplate.defaults);selected=-1;revision++;")
    path.write_text(source,encoding='utf-8')
    (project/'test/print_canvas_geometry_test.dart').write_text("""import 'package:flutter_test/flutter_test.dart';
import '../lib/print_canvas_geometry.dart';
void main(){
  const base={'x':15,'y':20,'w':40,'h':30};
  test('movement is normalized to printable dimensions and never changes size',(){
    expect(PrintCanvasGeometry.drag(base,dx:60,dy:20,width:300,height:200,resize:false,snap:false),{'x':35,'y':30,'w':40,'h':30});
    expect(PrintCanvasGeometry.drag(base,dx:900,dy:-900,width:300,height:200,resize:false,snap:false),{'x':60,'y':0,'w':40,'h':30});
    expect(base,{'x':15,'y':20,'w':40,'h':30});
  });
  test('resize keeps origin, snaps to grid and respects minimum and page edge',(){
    expect(PrintCanvasGeometry.drag(base,dx:11,dy:11,width:100,height:100,resize:true,snap:true),{'x':15,'y':20,'w':50,'h':40});
    expect(PrintCanvasGeometry.drag(base,dx:900,dy:900,width:100,height:100,resize:true,snap:true),{'x':15,'y':20,'w':85,'h':80});
    expect(PrintCanvasGeometry.drag(base,dx:-900,dy:-900,width:100,height:100,resize:true,snap:false),{'x':15,'y':20,'w':10,'h':15});
  });
  test('rejects invalid dimensions and nonfinite values',(){
    expect(()=>PrintCanvasGeometry.drag(base,dx:1,dy:1,width:0,height:100,resize:true,snap:false),throwsFormatException);
    expect(()=>PrintCanvasGeometry.drag(base,dx:double.nan,dy:1,width:100,height:100,resize:false,snap:false),throwsFormatException);
  });
}
""",encoding='utf-8')
    print('Studio: print canvas resize handles and undo/redo use real normalized exporter geometry.')
_print_canvas_editing()

# Independently editable original static labels and icons. Do not replace
# dynamic record values or user-entered text. Existing callbacks stay on
# their original controls; only literal source text/icon widget sites change.
def _native_text_and_icons():
    import ast,re,collections
    tree=ast.parse((overlay/'phase_one_source.py').read_text(encoding='utf-8'))
    ns={'re':re,'json':json}
    exec(compile(ast.Module(body=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in {'mask','close','scope_for','quote'}],type_ignores=[]),'text-icon-scanner','exec'),ns)
    mask,close,scope_for,quote=(ns[k] for k in ('mask','close','scope_for','quote'))
    module=project/'preview_modules/card_settings/lib/native_element.dart'
    dart=module.read_text(encoding='utf-8')
    def rep(a,b):
        nonlocal dart
        if dart.count(a)!=1:raise SystemExit('Native text/icon anchor: '+a[:110])
        dart=dart.replace(a,b,1)
    rep("      }else if(entry.key=='order'){","""      }else if(NativeLiteralStyle.keys.contains(entry.key)){
        NativeLiteralStyle.validate(id,entry.key,value);
      }else if(entry.key=='order'){""")
    rep("..remove('destination')..remove('actions')..remove('hidden')..remove('order');","..remove('destination')..remove('actions')..remove('hidden')..remove('order')..remove('labelText')..remove('iconName')..remove('textAlign')..remove('textWeight');")
    # Preserve content identity and layout when a visual-only copy is pasted.
    rep("if(existing.containsKey('order'))'order':existing['order']};","if(existing.containsKey('order'))'order':existing['order'],for(final key in NativeLiteralStyle.keys)if(existing.containsKey(key))key:existing[key]};")
    rep("        if(!id.contains('/screen/'))...[\n          number('order'","""        if(id.contains('/text/'))group('محتوى النص الثابت',Icons.text_fields,const Color(0xff168391),[
          TextFormField(key:ValueKey('native-label-'+id),initialValue:(draft['labelText']??'').toString(),maxLength:120,decoration:InputDecoration(labelText:'النص البديل',hintText:'اتركه فارغاً لاستعادة الأصل'),onChanged:(value)=>update((){if(value.trim().isEmpty){draft.remove('labelText');}else{draft['labelText']=value;}})),
          DropdownButtonFormField<String>(initialValue:(draft['textWeight']??'') as String,decoration:const InputDecoration(labelText:'وزن الخط'),items:[const DropdownMenuItem(value:'',child:Text('أصلي')),for(final e in NativeLiteralStyle.weights.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v)=>update((){if(v==null||v.isEmpty){draft.remove('textWeight');}else{draft['textWeight']=v;}})),
          DropdownButtonFormField<String>(initialValue:(draft['textAlign']??'') as String,decoration:const InputDecoration(labelText:'محاذاة النص'),items:[const DropdownMenuItem(value:'',child:Text('أصلية')),for(final e in NativeLiteralStyle.alignments.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v)=>update((){if(v==null||v.isEmpty){draft.remove('textAlign');}else{draft['textAlign']=v;}})),
        ]),
        if(id.contains('/icon/'))group('الأيقونة الأصلية',Icons.emoji_symbols,const Color(0xff8056c5),[
          Wrap(spacing:6,runSpacing:6,children:[
            ChoiceChip(label:const Text('أصلية'),selected:draft['iconName']==null,onSelected:(_)=>update(()=>draft.remove('iconName'))),
            for(final e in NativeLiteralStyle.icons.entries)ChoiceChip(label:Icon(e.value),tooltip:e.key,selected:draft['iconName']==e.key,onSelected:(_)=>update(()=>draft['iconName']=e.key)),
          ]),
          const Text('يغير الرمز فقط، ولا يغير الوظيفة المرتبطة بالزر.'),
        ]),
        if(!id.contains('/screen/'))...[
          number('order'""")
    dart+="""

class NativeLiteralStyle {
  static const keys={'labelText','textAlign','textWeight','iconName'};
  static const weights={'normal':'عادي','medium':'متوسط','bold':'عريض','heavy':'ثقيل'};
  static const alignments={'start':'بداية السطر','center':'وسط','end':'نهاية السطر','justify':'ضبط'};
  static const icons=<String,IconData>{
    'home':Icons.home_outlined,'school':Icons.school_outlined,'book':Icons.menu_book_outlined,
    'calendar':Icons.calendar_month_outlined,'edit':Icons.edit_outlined,'save':Icons.save_outlined,
    'add':Icons.add_circle_outline,'check':Icons.check_circle_outline,'search':Icons.search,
    'print':Icons.print_outlined,'file':Icons.description_outlined,'folder':Icons.folder_outlined,
    'settings':Icons.settings_outlined,'star':Icons.star_outline,'chart':Icons.bar_chart_outlined,
    'image':Icons.image_outlined,'person':Icons.person_outline,'bell':Icons.notifications_none,
    'table':Icons.table_chart_outlined,'delete':Icons.delete_outline,'copy':Icons.copy_outlined,
    'share':Icons.share_outlined,'link':Icons.link,'arrow':Icons.chevron_left,
  };
  static void validate(String id,String key,Object? value){
    final text=id.contains('/text/'),icon=id.contains('/icon/');
    final valid=switch(key){
      'labelText'=>text&&value is String&&value.trim().isNotEmpty&&value.length<=120,
      'textWeight'=>text&&weights.containsKey(value),
      'textAlign'=>text&&alignments.containsKey(value),
      'iconName'=>icon&&icons.containsKey(value),
      _=>false,
    };
    if(!valid)throw const FormatException('خاصية النص أو الأيقونة غير صالحة');
  }
  static Color? hex(Object? value)=>value is String&&RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(value)?Color(0xff000000|int.parse(value.substring(1),radix:16)):null;
}

class NativeStaticText extends StatelessWidget{
  const NativeStaticText({super.key,required this.id,required this.title,required this.original});
  final String id,title;
  final Text original;
  @override Widget build(BuildContext context){
    final controller=NativeElementScope.of(context);
    if(controller==null)return original;
    final data=original.data;
    // Rich or nonliteral text is never eligible for a content replacement.
    if(data==null)return original;
    final style=controller.style(id);
    final weight=switch(style['textWeight']){'normal'=>FontWeight.w400,'medium'=>FontWeight.w500,'bold'=>FontWeight.w700,'heavy'=>FontWeight.w900,_=>null};
    final alignment=switch(style['textAlign']){'start'=>TextAlign.start,'center'=>TextAlign.center,'end'=>TextAlign.end,'justify'=>TextAlign.justify,_=>null};
    final color=NativeLiteralStyle.hex(style['foreground']);
    final text=(style['labelText'] as String?)??data;
    final actual=weight==null&&alignment==null&&color==null&&text==data?original:Text(text,
      key:original.key,style:(original.style??const TextStyle()).copyWith(fontWeight:weight,color:color),
      strutStyle:original.strutStyle,textAlign:alignment??original.textAlign,textDirection:original.textDirection,
      locale:original.locale,softWrap:original.softWrap,overflow:original.overflow,textScaler:original.textScaler,
      maxLines:original.maxLines,semanticsLabel:original.semanticsLabel,textWidthBasis:original.textWidthBasis,
      textHeightBehavior:original.textHeightBehavior,selectionColor:original.selectionColor);
    return NativeElement(id:id,title:title,longPress:false,child:actual);
  }
}
class NativeStaticIcon extends StatelessWidget{
  const NativeStaticIcon({super.key,required this.id,required this.title,required this.original});
  final String id,title;
  final Icon original;
  @override Widget build(BuildContext context){
    final controller=NativeElementScope.of(context);
    if(controller==null)return original;
    final style=controller.style(id);
    final symbol=NativeLiteralStyle.icons[style['iconName']]??original.icon;
    final color=NativeLiteralStyle.hex(style['foreground']);
    final size=(style['iconSize'] as num?)?.toDouble();
    final actual=symbol==original.icon&&color==null&&size==null?original:Icon(symbol,key:original.key,
      color:color??original.color,size:size??original.size,semanticLabel:original.semanticLabel,textDirection:original.textDirection,
      fill:original.fill,weight:original.weight,grade:original.grade,opticalSize:original.opticalSize,
      shadows:original.shadows,applyTextScaling:original.applyTextScaling);
    return NativeElement(id:id,title:title,longPress:false,child:actual);
  }
}
"""
    design_path=project/'lib/appearance_design.dart'
    design=design_path.read_text(encoding='utf-8')
    anchor="||value.containsKey('order'))){"
    if design.count(anchor)!=1:raise SystemExit('Literal draft validation anchor changed')
    design=design.replace(anchor,"||value.containsKey('order')||value.keys.any(NativeLiteralStyle.keys.contains))){\n      for(final key in NativeLiteralStyle.keys){if(value.containsKey(key))NativeLiteralStyle.validate(e.key.toString(),key,value[key]);}",1)
    anchor="..remove('destination')..remove('actions')..remove('hidden')..remove('order');"
    if design.count(anchor)!=1:raise SystemExit('Literal draft visual extraction changed')
    design=design.replace(anchor,"..remove('destination')..remove('actions')..remove('hidden')..remove('order');for(final key in NativeLiteralStyle.keys){visual.remove(key);}",1)
    # Literal-only text; deliberately skip interpolated, dynamic, rich text,
    # typed returns and constructor lists with uncertain constraints.
    position=re.compile(r'(?P<position>\breturn\s+|=>\s*|\b(?:child|title|subtitle|label|leading|trailing|icon):\s*)(?P<const>const\s+)?(?P<kind>Text|Icon)\s*\(')
    static_text=re.compile(r'''\s*(['"])([^\\'"\n$]{1,120})\1\s*(?:,|\))''')
    static_icon=re.compile(r'\s*Icons\.(\w+)\s*(?:,|\))')
    roots=[project/'lib/native_preview',project/'preview_modules/sajli/lib',project/'preview_modules/library/lib/user']
    sites={};pending={};report=[]
    for folder in roots:
        for path in sorted(folder.rglob('*.dart')):
            name=path.relative_to(project).as_posix();scope=scope_for(name)
            if not scope:continue
            source=path.read_text(encoding='utf-8');masked=mask(source);edits=[];seen=collections.Counter();counts={'text':0,'icon':0}
            for m in position.finditer(masked):
                kind=m.group('kind');start=m.start('const') if m.group('const') else m.start('kind')
                end=close(masked,m.end()-1)
                prior=masked[max(0,m.start()-180):m.start()]
                if re.search(r'\b(?:Text|Icon)\s+\w+\s*\([^{};]*\)\s*(?:\{\s*)?$',prior):continue
                # Original labels/icons are only accepted in clearly Widget
                # positions, or a Widget-returning expression, not TextSpan.
                if m.group('position').strip() in ['return','=>'] and not re.search(r'\bWidget\s+(?:build|\w+)\s*\([^{};]*\)\s*(?:\{\s*)?$',prior):continue
                value=(static_text if kind=='Text' else static_icon).match(source[m.end():end])
                if value is None:continue
                label=value.group(2) if kind=='Text' else value.group(1)
                if not label.strip():continue
                # Source identity uses the original source expression and file,
                # never the displayed runtime value or a student's name.
                role=kind.lower()
                key=hashlib.sha256((name+'\0'+role+'\0'+re.sub(r'\s+','',source[start:end])).encode()).hexdigest()[:16]
                seen[key]+=1
                site='native/'+scope+'/'+role+'/'+key+('/'+str(seen[key]) if seen[key]>1 else '')
                title=('نص ثابت: ' if role=='text' else 'أيقونة: ')+label+' · '+path.name+':'+str(source.count('\n',0,start)+1)
                sites[site]=title;counts[role]+=1
                prefix=('const ' if m.group('const') else '')+'NativeStatic'+kind+'(id:'+quote(site)+',title:'+quote(title)+',original:'
                edits.extend([(start,prefix),(end,')')])
            if not edits:continue
            for pos,fragment in sorted(edits,key=lambda x:x[0],reverse=True):source=source[:pos]+fragment+source[pos:]
            if "import 'package:madrasati_cards/native_element.dart';" not in source and not re.search(r'^\s*part of\b',source,re.M):
                anchor="import 'package:flutter/material.dart';"
                if source.count(anchor)!=1:raise SystemExit('Static widget import '+name)
                source=source.replace(anchor,anchor+"\nimport 'package:madrasati_cards/native_element.dart';",1)
            pending[path]=source;report.append({'source':name,'scope':scope,**counts})
    if not sites:raise SystemExit('No literal controls found')
    cat=project/'lib/native_preview/native_site_catalog.dart'
    catalog=cat.read_text(encoding='utf-8')
    anchor='};\nconst nativeRedirectableSites'
    if catalog.count(anchor)!=1:raise SystemExit('Literal catalog anchor changed')
    catalog=catalog.replace(anchor,''.join('  '+quote(k)+':'+quote(v)+',\n' for k,v in sorted(sites.items()))+anchor,1)
    (project/'test/native_literal_style_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';
import '../lib/native_preview/native_site_catalog.dart';
void main(){
 test('literal controls persist only allowed bounded text and known icons',(){
   const label='native/records/text/label',icon='native/records/icon/symbol';
   expect(nativeSiteCatalog.keys.any((k)=>k.contains('/text/')),true);
   expect(nativeSiteCatalog.keys.any((k)=>k.contains('/icon/')),true);
   final c=NativeElementController({},onChanged:(m)=>AppearanceDesign.readElements(m));
   c.setStyle(label,{'labelText':'حفظ جديد','textWeight':'bold','textAlign':'center'});
   c.setStyle(icon,{'iconName':'book','iconSize':30});
   expect(AppearanceDesign.readElements(c.snapshot)[label]['labelText'],'حفظ جديد');
   expect(()=>c.setStyle('native/records/field/value',{'labelText':'غير مسموح'}),throwsFormatException);
   expect(()=>c.setStyle(icon,{'iconName':'unknown'}),throwsFormatException);
   expect(()=>c.setStyle(label,{'labelText':'x'*121}),throwsFormatException);
   c.copyVisual(c.style(label));expect(c.pasteVisual({}),isEmpty);
   expect(c.pasteVisual({'labelText':'مستقل'})['labelText'],'مستقل');
   c.dispose();
 });
 testWidgets('changing source label and icon preserves the original action and dynamic data',(t)async{
   const label='native/records/text/label',icon='native/records/icon/symbol';
   final c=NativeElementController({},onChanged:(_){});
   var calls=0;
   await t.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:Column(children:[
     FilledButton.icon(onPressed:()=>calls++,icon:const NativeStaticIcon(id:icon,title:'أيقونة',original:Icon(Icons.save)),label:const NativeStaticText(id:label,title:'زر الحفظ',original:Text('حفظ'))),
     const Text('بيانات سجل أصلية'),
   ])))));
   c.setStyle(label,{'labelText':'اعتماد','textWeight':'bold','foreground':'#176B59'});
   c.setStyle(icon,{'iconName':'book','iconSize':30});
   await t.pumpAndSettle();
   expect(find.text('حفظ'),findsNothing);
   expect(find.text('اعتماد'),findsOneWidget);
   expect(t.widget<Text>(find.text('اعتماد')).style!.fontWeight,FontWeight.w700);
   expect(find.byIcon(Icons.menu_book_outlined),findsOneWidget);
   expect(find.text('بيانات سجل أصلية'),findsOneWidget);
   await t.tap(find.text('اعتماد'));await t.pumpAndSettle();expect(calls,1);
   c.history(false);await t.pumpAndSettle();expect(find.byIcon(Icons.save),findsOneWidget);
   c.history(false);await t.pumpAndSettle();expect(find.text('حفظ'),findsOneWidget);
   await t.pumpWidget(const SizedBox.shrink());c.dispose();
 });
}
""".replace("'x'*121","List.filled(121,'x').join()"),encoding='utf-8')
    module.write_text(dart,encoding='utf-8')
    design_path.write_text(design,encoding='utf-8')
    cat.write_text(catalog,encoding='utf-8')
    for path,source in pending.items():path.write_text(source,encoding='utf-8')
    output=project/'build/studio-visual-audit/native-literal-inventory.json'
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps({'texts':sum(r['text'] for r in report),'icons':sum(r['icon'] for r in report),'files':report,'limits':['Literal source labels/icons only; runtime record text not changed']},ensure_ascii=False,indent=2),encoding='utf-8')
    print('Studio static native texts and icons:',len(sites),'additional independently editable source sites.')
_native_text_and_icons()

# Multi-page free layout: an actual shared document contract with independent
# pages, history and real page breaks in PDF, Word and Excel.
def _print_multiple_pages():
    pending={}
    def rep(name,a,b):
        path=project/name
        src=pending.get(path,path.read_text(encoding='utf-8'))
        if src.count(a)!=1:raise SystemExit('Multi-page print anchor mismatch: '+name+' '+a[:120])
        pending[path]=src.replace(a,b,1)
    p='lib/print_template.dart'
    rep(p,"'canvasHeight':120,'canvas':<dynamic>[],'canvasRepeat':false,","'canvasHeight':120,'canvas':<dynamic>[],'canvasPages':<dynamic>[],'canvasRepeat':false,")
    rep(p,"    for(final raw in blocks){","""    final extra=t['canvasPages'];
    if(extra is! List||extra.length>7||(extra.isNotEmpty&&t['canvasFullPage']!=true))throw const FormatException('صفحات التصميم الإضافية تتطلب وضع الصفحة الكاملة؛ الحد ثماني صفحات');
    for(final page in extra){if(page is! List||page.length>32)throw const FormatException('صفحة تصميم غير صالحة');}
    for(final raw in [...blocks,for(final page in extra)...(page as List)]){""")
    p='lib/print_template_page.dart'
    rep(p,"  List<Map> get blocks=>(t['canvas'] as List).cast<Map>();","""  int activeCanvasPage=0;
  List<dynamic> get extraCanvasPages=>(t['canvasPages']??=<dynamic>[]) as List;
  int get canvasPageCount=>1+extraCanvasPages.length;
  List<Map> get blocks=>(activeCanvasPage==0?t['canvas'] as List:extraCanvasPages[activeCanvasPage-1] as List).cast<Map>();
  void chooseCanvasPage(int index){
    if(gestureStart!=null||index<0||index>=canvasPageCount)return;
    setState((){activeCanvasPage=index;selected=-1;});
  }
  void addCanvasPage({bool duplicate=false}){
    if(gestureStart!=null||canvasPageCount>=8)return;
    _edit((){
      final content=duplicate?AdvancedForms.copy({'items':blocks})['items'] as List:<dynamic>[];
      t['canvasFullPage']=true;
      extraCanvasPages.add(content);
      activeCanvasPage=canvasPageCount-1;selected=-1;
    });
  }
  Future<void> removeCanvasPage()async{
    if(gestureStart!=null||canvasPageCount<=1)return;
    final index=activeCanvasPage;
    final ok=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(
      title:const Text('حذف صفحة التصميم؟'),
      content:const Text('تُحذف عناصر هذه الصفحة فقط. لا تُحذف بيانات السجلات أو ملفاتها. يمكن التراجع عن الحذف.'),
      actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('حذف الصفحة'))]));
    if(ok!=true||!mounted||index!=activeCanvasPage||gestureStart!=null)return;
    _edit((){
      if(index==0){t['canvas']=extraCanvasPages.removeAt(0);}else{extraCanvasPages.removeAt(index-1);}
      activeCanvasPage=index.clamp(0,canvasPageCount-1).toInt();selected=-1;
    });
  }
  void moveCanvasPage(int delta){
    final from=activeCanvasPage,to=from+delta;
    if(gestureStart!=null||to<0||to>=canvasPageCount)return;
    _edit((){
      final all=<dynamic>[t['canvas'],...extraCanvasPages];
      final item=all.removeAt(from);all.insert(to,item);
      t['canvas']=all.first;t['canvasPages']=all.skip(1).toList();
      activeCanvasPage=to;selected=-1;
    });
  }
  Widget pageSelector()=>Card(child:Padding(padding:const EdgeInsets.all(8),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
    Text('صفحات التصميم • '+canvasPageCount.toString(),style:Theme.of(context).textTheme.titleSmall),
    Wrap(spacing:5,runSpacing:5,children:[for(var i=0;i<canvasPageCount;i++)ChoiceChip(label:Text('صفحة '+(i+1).toString()),selected:activeCanvasPage==i,onSelected:(_)=>chooseCanvasPage(i))]),
    Wrap(spacing:5,runSpacing:5,children:[
      OutlinedButton.icon(onPressed:canvasPageCount<8?()=>addCanvasPage():null,icon:const Icon(Icons.note_add_outlined),label:const Text('صفحة جديدة')),
      OutlinedButton.icon(onPressed:canvasPageCount<8?()=>addCanvasPage(duplicate:true):null,icon:const Icon(Icons.copy_outlined),label:const Text('نسخ الصفحة')),
      IconButton(tooltip:'تقديم الصفحة',onPressed:activeCanvasPage>0?()=>moveCanvasPage(-1):null,icon:const Icon(Icons.arrow_upward)),
      IconButton(tooltip:'تأخير الصفحة',onPressed:activeCanvasPage+1<canvasPageCount?()=>moveCanvasPage(1):null,icon:const Icon(Icons.arrow_downward)),
      IconButton(tooltip:'حذف الصفحة الحالية',onPressed:canvasPageCount>1?removeCanvasPage:null,icon:const Icon(Icons.delete_outline)),
    ]),
    const Text('تُصدّر جميع الصفحات بالترتيب الحالي قبل جدول التقرير، مع فاصل صفحة لكل تصميم. الحد الأقصى ثماني صفحات.'),
  ])));""")
    rep(p,"  final canvasUndo=<List<dynamic>>[],canvasRedo=<List<dynamic>>[];","  final canvasUndo=<Map<String,dynamic>>[],canvasRedo=<Map<String,dynamic>>[];")
    rep(p,"  List<dynamic> canvasSnapshot()=>AdvancedForms.copy({'items':t['canvas']??[]})['items'] as List;","  Map<String,dynamic> canvasSnapshot()=>AdvancedForms.copy({'canvas':t['canvas']??[],'canvasPages':t['canvasPages']??[],'canvasFullPage':t['canvasFullPage']==true});")
    rep(p,"    setState((){t['canvas']=next;selected=-1;});","    setState((){t.addAll(next);activeCanvasPage=activeCanvasPage.clamp(0,canvasPageCount-1).toInt();selected=-1;});")
    rep(p,"      flag('canvasFullPage','تصميم صفحة مستقلة كاملة قبل التقرير'),","""      SwitchListTile(title:const Text('تصميم صفحات كاملة قبل التقرير'),value:t['canvasFullPage']==true,onChanged:extraCanvasPages.isNotEmpty?null:(v)=>_edit((){t['canvasFullPage']=v;activeCanvasPage=0;selected=-1;})),
      if(t['canvasFullPage']==true)pageSelector(),
      if(extraCanvasPages.isNotEmpty)const Text('لحذف وضع الصفحات الكاملة، احذف الصفحات الإضافية أولاً.'),""")
    rep(p,"      if(t['canvasFullPage']==true)const Text('تسبق مساحة التصميم التقرير الأصلي. PDF وWord يستخدمان صفحة مستقلة، وExcel يضيف فاصل طباعة بعد مساحة التصميم.'),","      if(t['canvasFullPage']==true)const Text('تسبق جميع صفحات التصميم التقرير الأصلي. PDF وWord يستخدمان صفحات مستقلة، وExcel يضيف فاصلاً بعد كل صفحة.'),")
    rep(p,"t=AdvancedForms.copy(PrintTemplate.defaults);selected=-1;revision++;","t=AdvancedForms.copy(PrintTemplate.defaults);activeCanvasPage=0;selected=-1;revision++;")
    p='lib/advanced_forms_export.dart'
    rep(p,"    final canvasFullPage=t['canvasFullPage']==true&&blocks.isNotEmpty;","""    final designPages=<List<Map>>[blocks,for(final raw in (t['canvasPages'] as List? ?? []))(raw as List).cast<Map>()];
    final canvasFullPage=t['canvasFullPage']==true&&(blocks.isNotEmpty||designPages.length>1);""")
    rep(p,"    pw.Widget canvas()=>pw.Container(width:usable,height:canvasHeight,child:pw.Stack(children:[for(final b in blocks)canvasBlock(b)]));","    pw.Widget canvas([List<Map>? page])=>pw.Container(width:usable,height:canvasHeight,child:pw.Stack(children:[for(final b in (page??blocks))canvasBlock(b)]));")
    rep(p,"    if(canvasFullPage)doc.addPage(pw.Page(pageFormat:pageFormat,margin:pw.EdgeInsets.all(n('margin')),textDirection:pw.TextDirection.rtl,theme:pw.ThemeData.withFont(base:font),build:(_)=>canvas()));","    if(canvasFullPage)for(final page in designPages){doc.addPage(pw.Page(pageFormat:pageFormat,margin:pw.EdgeInsets.all(n('margin')),textDirection:pw.TextDirection.rtl,theme:pw.ThemeData.withFont(base:font),build:(_)=>canvas(page)));}")
    rep(p,"""    String wordCanvas(){
      final blocks=(t['canvas'] as List).cast<Map>();
      if(blocks.isEmpty)return '';
      final full=t['canvasFullPage']==true;""","""    String wordCanvas(List<Map> blocks,int pageIndex){
      final full=t['canvasFullPage']==true;
      if(blocks.isEmpty&&!full)return '';""")
    rep(p,"        final b=blocks[i],id=1000+i;","        final b=blocks[i],id=1000+pageIndex*32+i;")
    rep(p,"    final body=StringBuffer();body.write(wordCanvas());if(t['canvasFullPage']==true&&(t['canvas'] as List).isNotEmpty)body.write('<w:p><w:r><w:br w:type=\"page\"/></w:r></w:p>');body.write(para","""    final body=StringBuffer();
    final designPages=<List<Map>>[(t['canvas'] as List).cast<Map>(),for(final raw in (t['canvasPages'] as List? ?? []))(raw as List).cast<Map>()];
    if(t['canvasFullPage']==true){
      if(designPages.first.isNotEmpty||designPages.length>1){
        for(var i=0;i<designPages.length;i++){
          body.write(wordCanvas(designPages[i],i));
          body.write('<w:p><w:r><w:br w:type="page"/></w:r></w:p>');
        }
      }
    }else{body.write(wordCanvas(designPages.first,0));}
    body.write(para""")
    rep(p,"    final full=t['canvasFullPage']==true&&blocks.isNotEmpty;","""    final designPages=<List<Map>>[blocks,for(final raw in (t['canvasPages'] as List? ?? []))(raw as List).cast<Map>()];
    final full=t['canvasFullPage']==true&&(blocks.isNotEmpty||designPages.length>1);""")
    rep(p,"    final reserve=blocks.isEmpty?0:full?(canvasHeight/280).ceil():1;","""    final reservePerPage=full?(canvasHeight/280).ceil():blocks.isEmpty?0:1;
    final reserve=reservePerPage*designPages.length;""")
    rep(p,"i<reserve?canvasHeight/reserve:","i<reserve?canvasHeight/reservePerPage:")
    rep(p,"    for(final b in blocks){\n      if(b['kind']=='table'){","""    for(var pageIndex=0;pageIndex<designPages.length;pageIndex++){
      for(final original in designPages[pageIndex]){
      final b={...original,'_canvasPage':pageIndex};
      if(b['kind']=='table'){""")
    rep(p,"      }else{expanded.add(b);}\n    }\n    for(var i=0;i<expanded.length;i++){","      }else{expanded.add(b);}\n      }\n    }\n    for(var i=0;i<expanded.length;i++){")
    rep(p,"      final x=(sheetWidth*part('x')*12700).round(),y=(canvasHeight*part('y')*12700).round();","""      final x=(sheetWidth*part('x')*12700).round();
      final localY=canvasHeight*part('y');
      final rowHeight=canvasHeight/reservePerPage;
      final rowInPage=(localY/rowHeight).floor().clamp(0,reservePerPage-1).toInt();
      final anchorRow=(b['_canvasPage'] as int)*reservePerPage+rowInPage;
      final y=((localY-rowInPage*rowHeight)*12700).round();""")
    rep(p,"<xdr:row>0</xdr:row><xdr:rowOff>$y</xdr:rowOff>","<xdr:row>$anchorRow</xdr:row><xdr:rowOff>$y</xdr:rowOff>")
    rep(p,"<rowBreaks count=\"1\" manualBreakCount=\"1\"><brk id=\"$reserve\" min=\"0\" max=\"16383\" man=\"1\"/></rowBreaks>","<rowBreaks count=\"${designPages.length}\" manualBreakCount=\"${designPages.length}\">${[for(var page=1;page<=designPages.length;page++) '<brk id=\"${page*reservePerPage}\" min=\"0\" max=\"16383\" man=\"1\"/>'].join()}</rowBreaks>")
    p='test/media_and_direct_actions_test.dart'
    rep(p," test('old profiles do not embed images silently'",""" test('three independent print design pages produce actual Word/Excel page breaks and distinct picture relationships',()async{
   final p=AdvancedForms.copy(mediaPage()),t=p['printTemplate'] as Map;
   final picture={'kind':'image','x':5,'y':5,'w':40,'h':30,'rowId':'row_001','fieldId':'photo'};
   t['canvasFullPage']=true;
   t['canvas']=[picture];
   t['canvasPages']=[[{...picture,'x':50}], [{'kind':'text','x':10,'y':10,'w':80,'h':30,'text':'صفحة ثالثة'}]];
   AdvancedForms.validatePage(p);
   final restored=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));
   expect(restored['pages'][0]['printTemplate']['canvasPages'],t['canvasPages']);
   final word=ZipDecoder().decodeBytes(AdvancedFormsExport.word(p));
   final excel=ZipDecoder().decodeBytes(AdvancedFormsExport.excel(p));
   for(final a in [word,excel]){
     for(final f in a.files.where((f)=>f.name.endsWith('.xml')||f.name.endsWith('.rels'))){XmlDocument.parse(utf8.decode(f.content as List<int>));}
   }
   final doc=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
   expect(doc.descendants.whereType<XmlElement>().where((e)=>e.name.local=='br'&&e.getAttribute('w:type')=='page').length,3);
   expect(doc.innerText,contains('صفحة ثالثة'));
   expect(word.files.any((f)=>f.name=='word/media/canvas1000.png'),true);
   expect(word.files.any((f)=>f.name=='word/media/canvas1032.png'),true);
   final sheet=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/worksheets/sheet1.xml').content as List<int>));
   final breaks=sheet.descendants.whereType<XmlElement>().where((e)=>e.name.local=='brk').map((e)=>int.parse(e.getAttribute('id')!)).toList();
   expect(breaks,hasLength(3));expect(breaks[1],breaks[0]*2);expect(breaks[2],breaks[0]*3);
   final drawing=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/drawings/drawing1.xml').content as List<int>));
   expect(drawing.descendants.whereType<XmlElement>().where((e)=>e.name.local=='oneCellAnchor').length,greaterThanOrEqualTo(3));
   expect(drawing.innerText,contains('صفحة ثالثة'));
   final pdf=await AdvancedFormsExport.pdf(p);expect(ascii.decode(pdf.take(4).toList()),'%PDF');
   t['canvasFullPage']=false;expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
   t['canvasFullPage']=true;t['canvasPages']=List.generate(8,(_)=>[]);expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
    for path,src in pending.items():path.write_text(src,encoding='utf-8')
    print('Studio: independent multi-page print canvas, history and actual PDF/Word/Excel export with unique page/media identifiers.')
_print_multiple_pages()

# Delete-event workflow, wired into the actual persistent row deletion
# paths. It can validate or block deletion, but never silently alter rows.
def _record_delete_events():
    pending={}
    def rep(name,a,b):
        path=project/name
        src=pending.get(path,path.read_text(encoding='utf-8'))
        if src.count(a)!=1:raise SystemExit('Delete-event anchor mismatch: '+name+' '+a[:120])
        pending[path]=src.replace(a,b,1)
    p='lib/row_workflow.dart'
    rep(p,"static const events = {'save':'كل حفظ','create':'إضافة سجل','update':'تعديل سجل'};","static const events = {'save':'كل حفظ','create':'إضافة سجل','update':'تعديل سجل','delete':'قبل حذف سجل'};")
    rep(p,"      if(s['event']!=null&&!events.containsKey(s['event']))fail('حدث غير مدعوم');","""      if(s['event']!=null&&!events.containsKey(s['event']))fail('حدث غير مدعوم');
      if(s['event']=='delete'){
        if(!['notice','block'].contains(a))fail('حدث الحذف يقبل رسالة أو منع الحذف فقط');
        final alternative=s['otherwise'];
        if(alternative!=null&&(alternative is! Map||!['notice','block'].contains(alternative['action'])))fail('بديل حدث الحذف يجب أن يكون رسالة أو منعاً');
      }""")
    rep(p,"if(!['create','update'].contains(event))fail('حدث غير صالح');","if(!['create','update','delete'].contains(event))fail('حدث غير صالح');")
    rep(p,"if(trigger!='save'&&trigger!=event){trace.add('$index: تخطي الحدث');continue;}","if(event=='delete'?trigger!='delete':trigger!='save'&&trigger!=event){trace.add('$index: تخطي الحدث');continue;}")
    p='lib/row_workflow_editor.dart'
    rep(p,"DropdownMenuItem(value:'update',child:Text('تعديل'))],onChanged:","DropdownMenuItem(value:'update',child:Text('تعديل')),DropdownMenuItem(value:'delete',child:Text('حذف'))],onChanged:")
    rep(p,"pick('حدث التشغيل',RowWorkflow.events,step['event']??'save',(v)=>step['event']=v),","""pick('حدث التشغيل',RowWorkflow.events,step['event']??'save',(v){
      step['event']=v;
      if(v=='delete'){
        if(!['block','notice'].contains(step['action'])){
          step['action']='notice';step['message']='راجع السجل قبل الحذف';
          step.remove('target');step.remove('source');step.remove('value');
        }
        final alternative=step['otherwise'];
        if(alternative is Map&&!['block','notice'].contains(alternative['action']))step.remove('otherwise');
      }
    }),
    if(step['event']=='delete')const Text('قبل حذف السجل: اختبر الشروط ثم اعرض رسالة أو امنع الحذف. لا تنفذ الحسابات على سجل سيحذف.'),""")
    p='lib/batch_records.dart'
    rep(p,"  static const numericActions=","""  /// Use one immutable snapshot and reject the entire selection if a
  /// deletion rule blocks even one row. No data are committed here.
  static ({Map<String,dynamic> page,List<String> messages}) removeSelected(Map page,Set<String> ids){
    if(ids.isEmpty)throw const FormatException('حدد سجلاً واحداً على الأقل');
    final all=AdvancedForms.maps(page['rows']);
    final chosen=all.where((r)=>ids.contains(r['id'])).toList();
    if(chosen.length!=ids.length)throw const FormatException('بعض السجلات لم تعد موجودة');
    final messages=<String>{};
    for(final row in chosen){
      try{
        final outcome=RowWorkflow.run(page,Map<String,dynamic>.from(row['values'] as Map),event:'delete');
        messages.addAll(outcome.messages);
      }catch(e){throw FormatException('أُلغي الحذف بالكامل؛ سجل '+row['id'].toString()+': '+e.toString());}
    }
    final next=AdvancedForms.copy(page);
    AdvancedForms.maps(next['rows']).removeWhere((r)=>ids.contains(r['id']));
    AdvancedForms.validatePage(next);
    return (page:next,messages:messages.take(30).toList());
  }
  static const numericActions=""")
    rep(p,"  void runQuery() {","""  Future<void> previewRemoval()async{
    final selected=queryRows;
    if(selected==null||selected.isEmpty)return;
    try{
      final next=BatchRecords.removeSelected(widget.page,selected.map((r)=>r['id'] as String).toSet());
      if(!mounted)return;
      final ok=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(
        title:Text('حذف '+selected.length.toString()+' سجل مطابق؟'),
        content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
          const Text('نجحت قواعد الحذف لكل السجلات المحددة. لن تُحفظ العملية حتى تؤكد، ويستخدم الحفظ النسخة الاحتياطية المشفرة والتحقق من العلاقات.'),
          for(final message in next.messages)Padding(padding:const EdgeInsets.only(top:8),child:Text(message)),
        ])),
        actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('اعتماد الحذف'))]));
      if(ok==true&&mounted)Navigator.pop(context,next.page);
    }catch(e){if(mounted)setState(()=>error=e.toString());}
  }
  void runQuery() {""")
    rep(p,"          if (queryRows!.isEmpty) const Text('لا توجد سجلات مطابقة'),","""          if(queryRows!.isEmpty)const Text('لا توجد سجلات مطابقة'),
          if(queryRows!.isNotEmpty)OutlinedButton.icon(onPressed:previewRemoval,icon:const Icon(Icons.delete_outline),label:const Text('اختبار حذف نتائج الاستعلام')),""")
    p='lib/advanced_forms_page.dart'
    path=project/p
    src=pending.get(path,path.read_text(encoding='utf-8'))
    start=src.index('  Future<void> remove(Map row)async{')
    end=src.index('\n  Future<void> export(',start)
    if end-start>1500:raise SystemExit('Unexpected original delete path')
    src=src[:start]+"""  Future<void> remove(Map row)async{
    final p=page;if(p==null||busy||failed)return;
    final baseline=jsonEncode(doc);
    try{
      final result=BatchRecords.removeSelected(p,{row['id'] as String});
      if(!mounted)return;
      final yes=await showDialog<bool>(context:context,builder:(c)=>AlertDialog(
        title:const Text('حذف سجل مساحة العمل؟'),
        content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
          const Text('نجحت قواعد الحذف الخاصة بالسجل. ستنشأ نسخة محلية مشفرة قبل اعتماد الحذف.'),
          for(final message in result.messages)Padding(padding:const EdgeInsets.only(top:8),child:Text(message)),
        ])),
        actions:[TextButton(onPressed:()=>Navigator.pop(c,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(c,true),child:const Text('حذف'))]));
      if(yes!=true||!mounted)return;
      if(busy||jsonEncode(doc)!=baseline){notice('تغيرت مساحة العمل؛ أعد اختبار الحذف');return;}
      final next=AdvancedForms.copy(doc),pages=AdvancedForms.maps(next['pages']);
      final index=pages.indexWhere((e)=>e['id']==p['id']);
      if(index<0)throw const FormatException('الصفحة الأصلية غير موجودة');
      pages[index]=result.page;
      await save(next,backup:true);
    }catch(e){if(mounted)notice(e);}
  }"""+src[end:]
    pending[path]=src
    p='test/studio_workflow_events_test.dart'
    rep(p,"void main(){","""void main(){
  test('delete event blocks a selection atomically and never runs save arithmetic',(){
    final p=sample()..['rows']=[
      {'id':'row_one','values':{'score':80,'weight':2}},
      {'id':'row_two','values':{'score':40,'weight':3}},
    ]..[RowWorkflow.key]=[
      action('multiply',{'target':'score','source':'weight'}),
      action('block',{'event':'delete','message':'سجل معتمد','conditions':[{'field':'score','op':'ge','value':'50'}]}),
      action('notice',{'event':'delete','message':'تحقق من حذف السجل'}),
    ];
    final original=AdvancedForms.copy(p);
    expect(()=>BatchRecords.removeSelected(p,{'row_one','row_two'}),throwsFormatException);
    expect(p,original);
    final deleted=BatchRecords.removeSelected(p,{'row_two'});
    expect(AdvancedForms.maps(deleted.page['rows']).single['id'],'row_one');
    expect(deleted.page['rows'][0]['values']['score'],80);
    expect(deleted.messages,['تحقق من حذف السجل']);
    expect(p,original);
    expect(RowWorkflow.run(p,{'score':40,'weight':3},event:'delete').values['score'],40);
    expect(RowWorkflow.run(p,{'score':80,'weight':2},event:'update').values['score'],160);
    expect(()=>BatchRecords.removeSelected(p,{'unknown'}),throwsFormatException);
  });
  test('delete actions cannot mutate rows directly or through an alternative',(){
    final p=sample()..[RowWorkflow.key]=[action('set',{'event':'delete','target':'score','value':'0'})];
    expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
    p[RowWorkflow.key]=[action('notice',{'event':'delete','message':'حذف','conditions':[{'field':'score','op':'eq','value':'1'}],'otherwise':action('set',{'target':'score','value':'0'})})];
    expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
  });
""")
    for path,src in pending.items():path.write_text(src,encoding='utf-8')
    print('Studio: real individual and atomic bulk deletion events with workflow rules, explicit confirmation and encrypted pre-change backups.')
_record_delete_events()

def _conditional_batch_fields():
    workflow = project / 'lib/row_workflow.dart'
    batch = project / 'lib/batch_records.dart'

    def replace(source, old, new):
        if source.count(old) != 1:
            raise SystemExit(f'Unexpected conditional batch field anchor: {old}')
        return source.replace(old, new)

    workflow_source = replace(
        workflow.read_text(encoding='utf-8'),
        'fields(Map page) => {',
        'fields(Map page, {bool includeConditional = false}) => {',
    )
    workflow_source = replace(
        workflow_source,
        "f['hidden'] != true && f['condition'] == null",
        "f['hidden'] != true && (includeConditional || f['condition'] == null)",
    )
    batch_source = batch.read_text(encoding='utf-8')
    batch_source = replace(
        batch_source,
        'fields(Map page) => RowWorkflow.fields(page);',
        '''fields(Map page, {bool includeConditional = false}) =>
      RowWorkflow.fields(page, includeConditional: includeConditional);''',
    )
    batch_source = replace(
        batch_source,
        'final fs = fields(page);',
        '''final fs = fields(page, includeConditional: true);
    final allFields = AdvancedForms.maps(page['fields']);''',
    )
    batch_source = replace(
        batch_source,
        "AdvancedForms.visible(f,r['values'] as Map,AdvancedForms.maps(page['fields']))",
        "AdvancedForms.visible(f,r['values'] as Map,allFields)",
    )
    batch_source = replace(
        batch_source,
        'final fs=fields(page);',
        'final fs=fields(page, includeConditional: true);',
    )
    batch_source = replace(
        batch_source,
        'late final fields = BatchRecords.fields(widget.page);',
        'late final fields = BatchRecords.fields(widget.page, includeConditional: true);',
    )
    workflow.write_text(workflow_source, encoding='utf-8')
    batch.write_text(batch_source, encoding='utf-8')

_conditional_batch_fields()


def _conditional_workflow_operands():
    workflow = project / 'lib/row_workflow.dart'
    editor = project / 'lib/row_workflow_editor.dart'

    def replace(source, old, new):
        if source.count(old) != 1:
            raise SystemExit(f'Unexpected conditional workflow anchor: {old}')
        return source.replace(old, new)

    src = workflow.read_text(encoding='utf-8')
    src = "import 'advanced_forms_model.dart';\n\n" + src
    src = replace(src, 'final fs=fields(page);', 'final fs=fields(page, includeConditional: true);')
    src = replace(src, 'validate(page);final fs=fields(page),values=', 'validate(page);final fs=fields(page, includeConditional: true),values=')
    src = replace(src, '    var index=0;', '''    final schema = AdvancedForms.maps(page['fields']);
    bool visible(Object? id) =>
        id is String && fs.containsKey(id) && AdvancedForms.visible(fs[id]!, values, schema);

    // A hidden operand is unknown. Neither negation nor an alternative
    // action can turn an unknown result into an authorization to act.
    bool? evaluate(Map condition) {
      if (!condition.containsKey('conditions')) {
        if (!visible(condition['field']) ||
            (condition.containsKey('source') && !visible(condition['source']))) {
          return null;
        }
        return matches(condition, values, fs);
      }
      final result = _evaluateGroup((condition['conditions'] as List).cast<Map>(),
          all: condition['mode'] == 'all', evaluate: evaluate);
      return result == null ? null : condition['negate'] == true ? !result : result;
    }

    var index=0;''')
    src = replace(src, "      final applies=cs.isEmpty||(s['mode']=='all'?cs.every((c)=>matches(c,values,fs)):cs.any((c)=>matches(c,values,fs)));", '''      final applies = cs.isEmpty ? true :
          _evaluateGroup(cs, all: s['mode'] == 'all', evaluate: evaluate);
      if (applies == null) {
        trace.add('$index: تخطي شرط يعتمد على حقل مخفي');
        continue;
      }''')
    src = replace(src, "      final target=s['target'] as String,f=fs[target]!;", """      final target=s['target'] as String,f=fs[target]!;
      if (!visible(target) || (s.containsKey('source') && !visible(s['source']))) {
        fail('الحقل الهدف أو المصدر مخفي: ${f['label']}');
      }""")
    src = replace(src, '  static RowWorkflowResult run(', '''  static bool? _evaluateGroup(Iterable<Map> conditions, {
    required bool all,
    required bool? Function(Map) evaluate,
  }) {
    var unknown = false;
    for (final condition in conditions) {
      final result = evaluate(condition);
      if (result == !all) return !all;
      unknown = unknown || result == null;
    }
    return unknown ? null : all;
  }

  static RowWorkflowResult run(''')
    studio = editor.read_text(encoding='utf-8')
    studio = studio.replace('RowWorkflow.fields(page)', 'RowWorkflow.fields(page, includeConditional: true)')
    studio = studio.replace('RowWorkflow.fields(widget.page)', 'RowWorkflow.fields(widget.page, includeConditional: true)')
    studio = studio.replace('أضف حقولاً ظاهرة غير مشروطة إلى المخطط', 'أضف حقولاً قابلة للتحرير إلى المخطط')
    studio = replace(studio, 'AdvancedForms.validateRow(widget.page,r.values);', "if(event!='delete')AdvancedForms.validateRow(widget.page,r.values);")
    studio = replace(studio, 'final r=RowWorkflow.run(widget.page,values,event:event);', "final r=RowWorkflow.run(widget.page,values,event:event);final schema=AdvancedForms.maps(widget.page['fields']);")
    studio = replace(studio, 'for(final e in r.values.entries)', "for(final e in r.values.entries)if(schema.any((f)=>f['id']==e.key&&AdvancedForms.visible(f,r.values,schema)))")
    workflow.write_text(src, encoding='utf-8')
    editor.write_text(studio, encoding='utf-8')


_conditional_workflow_operands()


def _native_draft_engine_saves():
    native = project / 'lib/native_preview/native_section.dart'
    section = project / 'lib/section_preview.dart'

    def replace(source, old, new, count=1):
        if source.count(old) != count:
            raise SystemExit(f'Unexpected native draft engine anchor: {old}')
        return source.replace(old, new)

    source = native.read_text(encoding='utf-8')
    source = replace(source, 'this.liveCustomControls});', 'this.liveCustomControls,this.readSection,this.onEngineSave});')
    source = replace(source, '  final String scope,repo,branch;', '''  final Map<String,dynamic> Function(String)? readSection;
  final void Function(String, Map<String,dynamic>)? onEngineSave;
  final String scope,repo,branch;''')
    source = replace(source, '=>Map<String,dynamic>.from(widget.sections[scope] as Map? ?? {});',
                     '=>widget.readSection?.call(scope) ?? Map<String,dynamic>.from(widget.sections[scope] as Map? ?? {});')
    source = replace(source, 'sharedEditor:editor', 'sharedEditor:editor,readSection:widget.readSection,onEngineSave:widget.onEngineSave', 2)
    source = replace(source, 'final settings=scope==widget.scope?widget.settings:settingsFor(scope);',
                     'final settings=widget.readSection != null || scope != widget.scope ? settingsFor(scope) : widget.settings;')
    source = replace(source, "    switch(scope){\n      case 'schedule':return ScheduleLab(settings:settings,startDistribution:tool=='7');\n      case 'notifications':return BellLab(settings:settings,editFirst:tool=='1');",
                     """    final save = widget.onEngineSave;
    void saveEngine(Map<String,dynamic> value) {
      save!(scope, value);
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('حُفظت إعدادات المحرك في المسودة')));
    }
    switch(scope){
      case 'schedule':return ScheduleLab(settings:settings,startDistribution:tool=='7',onSave:save==null?null:saveEngine);
      case 'notifications':return BellLab(settings:settings,editFirst:tool=='1',onSave:save==null?null:saveEngine);""")
    # Keep both ways of entering an original tool on the same live draft.
    source = replace(source, 'onEngineSave:widget.onEngineSave)));}',
                     'onEngineSave:widget.onEngineSave,liveCustomControls:widget.liveCustomControls)));}')
    start = source.index('    if(!NativeActions.enabled(id,settingsFor(scope)))return;', source.index('  void openRoute(String id){'))
    end = source.index('\n  }', start)
    source = source[:start] + '    go(scope,tool);' + source[end:]
    preview = section.read_text(encoding='utf-8')
    preview = "import 'local_functional.dart';\n" + preview
    preview = replace(preview, '  void openNative([String? id]){', '''  void saveEngineDraft(String scope, Map<String,dynamic> values) {
    if (!mounted || !widget.allowEditing) throw StateError('أغلقت مسودة القسم');
    final next = controlCopy(document);
    final targets = next.putIfAbsent('sections', () => <String,dynamic>{}) as Map;
    targets[scope] = {
      'cards': <dynamic>[],
      ...section(scope),
      LocalFunctional.key: LocalFunctional.read(scope, values),
    };
    if (session.apply(next)) setState(() => document = session.document);
  }
  void openNative([String? id]){''')
    preview = replace(preview, 'toolId:id,appearance:', 'toolId:id,readSection:section,onEngineSave:widget.allowEditing?saveEngineDraft:null,appearance:')
    source = replace(source, 'return Theme(data:AppearanceDesign.theme(Theme.of(context),widget.currentAppearance,widget.scope),child:snapshot.data!);', '''final tool=widget.toolId;
    final child=snapshot.data!;
    return Theme(
      data:AppearanceDesign.theme(Theme.of(context),widget.currentAppearance,widget.scope),
      child:tool==null?child:NativeScreenSurface(
        id:'native/${widget.scope}/screen/route_$tool',
        title:NativeActions.targets['${widget.scope}/$tool']??tool,
        child:child,
      ),
    );''')
    native.write_text(source, encoding='utf-8')
    section.write_text(preview, encoding='utf-8')


def _atomic_module_draft_rollback():
    path = project / 'lib/module_history.dart'
    src = path.read_text(encoding='utf-8')
    old = "final list=scope=='home'?draft['cards'] as List:((draft['sections'] as Map)[scope] as Map)['cards'] as List;"
    if src.count(old) != 1:
        raise SystemExit('Unexpected module rollback cards anchor')
    src = src.replace(old, """final candidate=clone(draft);final list=scope=='home'?candidate['cards'] as List:((candidate['sections'] as Map)[scope] as Map)['cards'] as List;""")
    old = "record['state']='rolledBack';draft['replacementHistory']=log;DesignContract.parse(jsonEncode(draft));"
    if src.count(old) != 1:
        raise SystemExit('Unexpected module rollback commit anchor')
    src = src.replace(old, """record['state']='rolledBack';candidate['replacementHistory']=log;
    DesignContract.parse(jsonEncode(candidate));
    if(scope=='home'){draft['cards']=list;}else{((draft['sections'] as Map)[scope] as Map)['cards']=list;}
    draft['replacementHistory']=log;""")
    path.write_text(src, encoding='utf-8')
    path = project / 'test/appearance_and_module_history_test.dart'
    src = path.read_text(encoding='utf-8')
    src = src.replace('expect(cards.first[\'title\'],old[\'title\']);', "expect((d['cards'] as List).first['title'],old['title']);")
    anchor = "  test('GitHub archive only uses validated public source URL',(){"
    if src.count(anchor) != 1:
        raise SystemExit('Unexpected module rollback test anchor')
    src = src.replace(anchor, """  test('failed rollback keeps the replacement and history intact', () {
    final current = studioDefaults.map(copyMap).toList();
    final before = copyMap(current.first)..['title'] = '';
    final draft = <String,dynamic>{
      'schema': 1,
      'cards': current,
      'replacementHistory': ModuleHistory.append(null, 'home', before, current.first),
    };
    final snapshot = copyMap(draft);
    expect(() => ModuleHistory.rollback(draft, (draft['replacementHistory'] as List).single), throwsFormatException);
    expect(draft, snapshot);
  });
""" + anchor)
    path.write_text(src, encoding='utf-8')


_native_draft_engine_saves()
_atomic_module_draft_rollback()

(project / 'test/native_engine_draft_save_test.dart').write_text("""import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_admin/local_functional.dart';
import 'package:madrasati_admin/main.dart';
import 'package:madrasati_admin/native_preview/bell_lab.dart';
import 'package:madrasati_admin/native_preview/native_section.dart';
import 'package:madrasati_admin/native_preview/schedule_lab.dart';
import 'package:madrasati_cards/native_element.dart';

void main() {
  for (final scope in ['schedule', 'notifications']) {
    testWidgets('native engine saves to its own draft scope: $scope', (tester) async {
      final saves = <String, Map<String, dynamic>>{};
      await tester.pumpWidget(ManagerMaterialApp(dark: false, home: NativeSectionPreview(
        scope: scope, settings: const {}, sections: const {}, dark: false,
        onEngineSave: (id, value) => saves[id] = LocalFunctional.read(id, value),
      )));
      await tester.pumpAndSettle();
      if (scope == 'schedule') {
        final lab = tester.widget<ScheduleLab>(find.byType(ScheduleLab));
        lab.onSave!({'localCap': 4});
        expect(saves[scope]!['localCap'], 4);
      } else {
        final lab = tester.widget<BellLab>(find.byType(BellLab));
        lab.onSave!(LocalFunctional.bellSnapshot(LocalFunctional.bellState({})));
        expect(saves[scope]!['week'], hasLength(7));
      }
      expect(saves.keys, [scope]);
    });
  }

  testWidgets('native tool has an independent editable surface', (tester) async {
    await tester.pumpWidget(ManagerMaterialApp(dark: true, home: NativeSectionPreview(
      scope: 'schoolTools', toolId: 'curriculum', settings: const {},
      sections: const {}, dark: true, onElementAppearanceChanged: (_) {},
    )));
    await tester.pumpAndSettle();
    final matches = tester.widgetList<NativeScreenSurface>(find.byType(NativeScreenSurface));
    expect(matches.map((surface) => surface.id), contains('native/schoolTools/screen/route_curriculum'));
  });
}
""", encoding='utf-8')


def _independent_question_screens():
    directory = project / 'lib/native_preview/asilati'
    frame = directory / 'ui.dart'
    text = frame.read_text()
    signature = 'const Frame({super.key,required this.title,'
    if text.count(signature) != 1:
        raise SystemExit('Question screen constructor changed')
    text = text.replace(signature, 'final String? screenId; const Frame({super.key,this.screenId,required this.title,')
    start = 'screen:true,child:Scaffold(appBar:AppBar(title:Column'
    if text.count(start) != 1:
        raise SystemExit('Question screen layout changed')
    text = text.replace(start, 'screen:true,child:_page(c));\n Widget _page(BuildContext c){final page=Scaffold(appBar:AppBar(title:Column')
    end = 'children:children))))));}'
    if text.count(end) != 1:
        raise SystemExit('Question screen body changed')
    text = text.replace(end, """children:children)))));
    final id=screenId;
    return id==null?page:NativeScreenSurface(id:id,title:title,child:page);
  }}""")
    heading = 'title:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(title,style:const TextStyle(fontWeight:FontWeight.bold,fontSize:21)),Text(subtitle,style:Theme.of(c).textTheme.bodySmall)])'
    if text.count(heading) != 1:
        raise SystemExit('Question page heading changed')
    text = text.replace(heading, "title:Text(title,maxLines:1,overflow:TextOverflow.ellipsis)")
    text = text.replace('final page=Scaffold(', """final content=[
      if (subtitle.trim().isNotEmpty)
        Padding(padding:const EdgeInsets.only(bottom:12),
          child:Text(subtitle,style:Theme.of(c).textTheme.bodyMedium)),
      ...children,
    ];final page=Scaffold(""")
    begin = text.index('Widget _page(BuildContext c)')
    finish = text.index('final id=screenId;', begin)
    text = text[:begin] + text[begin:finish].replace('children:children','children:content') + text[finish:]
    frame.write_text(text)
    import re
    count = 0
    for path in sorted(directory.glob('*.dart')):
        source = path.read_text()
        def add_id(match):
            nonlocal count
            # Static call-site identity survives locale, edited titles and record changes.
            owners = re.findall(r'^class\s+(\w+)', source[:match.start()], re.M)
            if not owners:
                raise SystemExit(f'Missing screen owner in {path.name}')
            owner = owners[-1].lstrip('_')
            identifier = f'native/questions/screen/{path.stem}_{owner}'
            if identifier in seen:
                raise SystemExit(f'Ambiguous frame identity: {identifier}')
            seen.add(identifier)
            count += 1
            return f"Frame(screenId:'{identifier}',title:"
        seen = set()
        updated = re.sub(r'\bFrame\(title:', add_id, source)
        if source != updated:
            path.write_text(updated)
    if not count:
        raise SystemExit('No original question screens found')
    print(f'Integrated {count} independent question screen designs.')


_independent_question_screens()


def _section_card_geometry():
    shutil.copyfile(overlay / 'lib/card_geometry.dart', project / 'lib/card_geometry.dart')
    def edit(name, changes):
        path = project / 'lib' / name
        src = path.read_text()
        for old, new in changes:
            if src.count(old) != 1:
                raise SystemExit(f'Unexpected geometry anchor in {name}: {old}')
            src = src.replace(old, new)
        path.write_text("import 'card_geometry.dart';\n" + src)
    edit('design_contract.dart', [("      final drawerOrder=row['drawerOrder'];",
        "      CardGeometry.validate(row['geometry']);\n      final drawerOrder=row['drawerOrder'];")])
    edit('studio.dart', [
      ("  Widget appearance()=>Column", """  Widget geometryControls() {
    final geometry = Map<String,dynamic>.from(item['geometry'] as Map? ?? {});
    void update(String key, Object value) => setState(() {
      item['geometry'] = {'type':'rectangle', ...geometry, key:value};
    });
    Widget slider(String key, String label, double min, double max, double fallback) {
      final value = (geometry[key] as num? ?? fallback).toDouble();
      return Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text('$label • ${value.round()}'),
        Slider(value:value,min:min,max:max,divisions:(max-min).round(),
          onChanged:(n)=>update(key,n.round())),
      ]);
    }
    return Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Wrap(spacing:8,children:[
        ChoiceChip(label:const Text('تلقائي'),selected:geometry.isEmpty,
          onSelected:(_)=>setState(()=>item.remove('geometry'))),
        for(final e in CardGeometry.labels.entries)
          ChoiceChip(label:Text(e.value),selected:geometry['type']==e.key,
            onSelected:(_)=>update('type',e.key)),
      ]),
      if(geometry.isNotEmpty)...[
        slider('width','العرض',96,600,180),
        if(!['circle','square'].contains(geometry['type']))slider('height','الارتفاع',80,400,112),
        if(geometry['type']=='custom')
          for(final e in {'topStart':'أعلى البداية','topEnd':'أعلى النهاية','bottomStart':'أسفل البداية','bottomEnd':'أسفل النهاية'}.entries)
            slider(e.key,'استدارة ${e.value}',0,100,16),
      ],
    ]);
  }
  Widget appearance()=>Column"""),
      ("    const SizedBox(height:16),TextField(controller:hex", "    geometryControls(),\n    const SizedBox(height:16),TextField(controller:hex"),
      ("      Center(child:ConstrainedBox(constraints:BoxConstraints(maxWidth:square?170:440)", "      Center(child:CardGeometry.wrap(item,ConstrainedBox(constraints:BoxConstraints(maxWidth:square?170:440)"),
      ("Expanded(child:text)])))),\n      const SizedBox(height:8),Text(previewLabel", "Expanded(child:text)]))))),\n      const SizedBox(height:8),Text(previewLabel"),
    ])
    edit('section_preview.dart', [
      ("if(style.isNotEmpty)return SizedBox(width:w,child:PreviewStyledCard", "if(style.isNotEmpty)return CardGeometry.wrap(c,SizedBox(width:w,child:PreviewStyledCard"),
      ("onLongPress:widget.allowEditing?()=>editCard(c):null));\n        final color=", "onLongPress:widget.allowEditing?()=>editCard(c):null)));\n        final color="),
      ("        return SizedBox(width:['hero','list'].contains(shape)?w:(w-8*(actual-1))/actual,", "        return CardGeometry.wrap(c,SizedBox(width:c['geometry'] is Map?null:['hero','list'].contains(shape)?w:(w-8*(actual-1))/actual,"),
      ("Expanded(child:text)])))));", "Expanded(child:text)]))))));"),
    ])


_section_card_geometry()

def _native_card_geometry():
    package = project / 'preview_modules/card_settings/lib'
    geometry = project / 'lib/card_geometry.dart'
    (package / 'card_geometry.dart').write_text(geometry.read_text())
    geometry.write_text("export 'package:madrasati_cards/card_geometry.dart';\n")
    path = package / 'native_element.dart'
    src = "import 'card_geometry.dart';\n" + path.read_text()
    def change(old, new):
        nonlocal src
        if src.count(old)!=1:
            raise SystemExit('Unexpected native geometry anchor: '+old)
        src=src.replace(old,new)
    change("}else if(entry.key=='radius'||entry.key=='font'){", """}else if(entry.key=='geometry'){
        CardGeometry.validate(value);
      }else if(entry.key=='radius'||entry.key=='font'){""")
    ui=(project/'lib/studio.dart').read_text().split('  Widget geometryControls() {',1)[1].split('  Widget appearance()=>',1)[0]
    ui=ui.replace("item['geometry']", "draft['geometry']").replace("item.remove('geometry')","draft.remove('geometry')").replace('setState(', 'updateDialog(').replace('void update(', 'void updateGeometry(').replace('=>update(', '=>updateGeometry(')
    anchor='      Widget group(String label,IconData icon,Color accent,List<Widget> children)'
    change(anchor, '      final updateDialog=update;\n      Widget geometryControls() {'+ui+anchor)
    change("group('الأبعاد والشكل',Icons.aspect_ratio,const Color(0xff168d73),[number", "group('الأبعاد والشكل',Icons.aspect_ratio,const Color(0xff168d73),[if(id.contains('/card/'))geometryControls(),number")
    change("return Visibility(visible:screen||style['hidden']!=true||controller.editing,", "return CardGeometry.wrap(style,Visibility(visible:screen||style['hidden']!=true||controller.editing,")
    change("    ])));\n  }\n}", "    ]))));\n  }\n}")
    path.write_text(src)
    path=project/'lib/appearance_design.dart'
    src=path.read_text().replace("||value.keys.any(NativeLiteralStyle.keys.contains)", "||value.containsKey('geometry')||value.keys.any(NativeLiteralStyle.keys.contains)").replace("final visual=clone(value)..remove('destination')","CardGeometry.validate(value['geometry']);final visual=clone(value)..remove('geometry')..remove('destination')")
    path.write_text("import 'card_geometry.dart';\n"+src)

_native_card_geometry()

shutil.copyfile(overlay / "test/card_geometry_test.dart", project / "test/card_geometry_test.dart")


def _section_screen_profiles():
    path = project / 'lib/native_preview/native_section.dart'
    source = path.read_text(encoding='utf-8')
    replacements = {
        'child:tool==null?child:NativeScreenSurface(': 'child:NativeScreenSurface(',
        "id:'native/${widget.scope}/screen/route_$tool',":
            "id:'native/${widget.scope}/screen/${tool == null ? 'overview' : 'route_$tool'}',",
        "title:NativeActions.targets['${widget.scope}/$tool']??tool,":
            "title:NativeActions.targets['${widget.scope}/$tool']??targetLabels[widget.scope]??widget.scope,",
        'onCurriculum:()=>Navigator.of(context).push(MaterialPageRoute<void>(builder:(_)=>const CurriculumProgressPage()))':
            "onCurriculum:()=>go('schoolTools','curriculum')",
    }
    for before, after in replacements.items():
        if source.count(before) != 1:
            raise SystemExit(f'Unexpected original screen route: {before}')
        source = source.replace(before, after)
    path.write_text(source, encoding='utf-8')

    path = project / 'preview_modules/card_settings/lib/native_element.dart'
    source = path.read_text(encoding='utf-8')
    anchor = 'final defaultRadius=screen?const [16.0,22.0,12.0][family]:18.0;'
    profile = """final section = screen ? id.split('/')[1] : null;
    final profile = switch (section) {
      'schedule' => (16.0, 12.0, Icons.calendar_month_outlined),
      'records' => (12.0, 16.0, Icons.assignment_outlined),
      'library' => (20.0, 14.0, Icons.menu_book_outlined),
      'schoolTools' => (18.0, 16.0, Icons.school_outlined),
      'lists' => (12.0, 12.0, Icons.checklist_outlined),
      'khattati' => (20.0, 16.0, Icons.edit_calendar_outlined),
      'notifications' => (22.0, 14.0, Icons.notifications_outlined),
      _ => null,
    };
    final defaultRadius=screen?(profile?.$1 ?? const [16.0,22.0,12.0][family]):18.0;"""
    if source.count(anchor) != 1:
        raise SystemExit('Unexpected native screen theme')
    source = source.replace(anchor, profile)
    source = source.replace("horizontal:const [12.0,16.0,10.0][family]",
                            "horizontal:profile?.$2 ?? const [12.0,16.0,10.0][family]")
    source = source.replace("screen?Icons.dashboard_customize_outlined:Icons.style_outlined",
                            "screen?(profile?.$3 ?? Icons.dashboard_customize_outlined):Icons.style_outlined")
    path.write_text(source, encoding='utf-8')


_section_screen_profiles()

from manager_workspace import install as install_manager_workspace
install_manager_workspace(project)
