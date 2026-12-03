import 'package:flutter_test/flutter_test.dart';
import '../lib/advanced_forms_model.dart';
import '../lib/row_workflow.dart';
import '../lib/batch_records.dart';
import '../lib/native_actions.dart';
Map<String,dynamic> sample()=>AdvancedForms.page('درجات')..['fields']=[
  for(final id in ['score','weight','result']){'id':id,'label':id,'type':'number','required':false,'hidden':false},
];
Map<String,dynamic> action(String a,Map<String,dynamic> extra)=>{'action':a,'mode':'all','conditions':<dynamic>[],...extra};
void main(){
  test('save and delete rules use conditional fields only while visible', () {
    final page = sample();
    AdvancedForms.maps(page['fields']).first['condition'] = {
      'field': 'weight', 'op': 'greater', 'value': '1', 'action': 'show',
    };
    final scoreCondition = {'field': 'score', 'op': 'gt', 'value': '50'};
    page[RowWorkflow.key] = [
      action('copy', {'target': 'result', 'source': 'score',
        'conditions': [scoreCondition]}),
      action('block', {'event': 'delete', 'message': 'درجة معتمدة',
        'conditions': [scoreCondition]}),
      action('notice', {'event': 'delete', 'message': 'درجة دون الحد',
        'conditions': [{'mode': 'all', 'negate': true, 'conditions': [scoreCondition]}],
        'otherwise': action('notice', {'message': 'درجة فوق الحد'})}),
    ];
    final values = <String, dynamic>{'score': 70, 'weight': 2, 'result': 0};
    expect(RowWorkflow.run(page, values).values['result'], 70);
    expect(() => RowWorkflow.run(page, values, event: 'delete'), throwsFormatException);
    final hidden = {...values, 'weight': 1};
    expect(RowWorkflow.run(page, hidden).values, hidden);
    expect(RowWorkflow.run(page, hidden, event: 'delete').messages, isEmpty);
    expect(RowWorkflow.run(page, {...values, 'score': 20}, event: 'delete').messages,
        ['درجة دون الحد']);
    expect(values['result'], 0);

    page[RowWorkflow.key] = [action('copy', {'target': 'result', 'source': 'score'})];
    expect(() => RowWorkflow.run(page, hidden), throwsFormatException);
    page[RowWorkflow.key] = [action('set', {'target': 'score', 'value': '100'})];
    expect(() => RowWorkflow.run(page, hidden), throwsFormatException);
  });
  test('teacher tools resolve to distinct native entry points',(){
    final resolved=['search','student','classroom','analytics','schedule'].map((id)=>NativeActions.resolve('schoolTools/$id')).toList();
    expect(resolved.toSet().length,5);
    expect(resolved,['records/search','records/0','records/classroom','records/4','schedule/7']);
    for(final id in resolved){expect(NativeActions.targets.containsKey(id),true);}
    expect(NativeActions.enabled('records/search',{'functions':{'0':{'enabled':false}}}),false);
    expect(NativeActions.enabled('records/classroom',{'functions':{'1':{'enabled':false}}}),false);
  });
  test('creation event uses field operands, percentage and rounding only on creation',(){
    final p=sample()..[RowWorkflow.key]=[
      action('copy',{'event':'create','target':'result','source':'score'}),
      action('percent',{'event':'create','target':'result','source':'weight','conditions':[{'field':'score','op':'gt','source':'weight'}]}),
      action('round',{'event':'create','target':'result','value':'2'}),
    ];
    final before=<String,dynamic>{'score':82.5,'weight':30.0,'result':7.0};
    AdvancedForms.validatePage(p);
    expect(RowWorkflow.run(p,before,event:'create').values['result'],24.75);
    expect(RowWorkflow.run(p,before,event:'update').values['result'],7.0);
    expect(before['result'],7.0);
    final decoded=AdvancedForms.decode(AdvancedForms.encode({'schema':1,'pages':[p]}));
    expect((decoded['pages'] as List).single[RowWorkflow.key],p[RowWorkflow.key]);
  });
  test('field division by zero aborts transaction',(){
    final p=sample()..[RowWorkflow.key]=[action('divide',{'target':'score','source':'weight'})];
    final row=<String,dynamic>{'score':60,'weight':0};
    expect(()=>RowWorkflow.run(p,row),throwsFormatException);
    expect(row['score'],60);
  });
  test('invalid events and rounding rejected',(){
    final p=sample()..[RowWorkflow.key]=[action('notice',{'message':'تنبيه','event':'unknown'})];
    expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
    p[RowWorkflow.key]=[action('round',{'target':'score','value':'9'})];
    expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
  });
  test('bulk update runs update event only',(){
    final p=sample()..['rows']=[{'id':'row_one','values':{'score':40,'weight':2}}]..[RowWorkflow.key]=[
      action('set',{'event':'create','target':'score','value':'100'}),
      action('multiply',{'event':'update','target':'score','source':'weight'}),
    ];
    final next=BatchRecords.prepare(p,filter:'score',comparison:'eq',matchValue:'40',target:'score',action:'add',value:'5');
    expect(next['rows'][0]['values']['score'],90);
    expect(p['rows'][0]['values']['score'],40);
  });
}
