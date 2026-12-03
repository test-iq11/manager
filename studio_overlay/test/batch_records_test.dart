import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_admin/advanced_forms_model.dart';
import 'package:madrasati_admin/batch_records.dart';

Map<String,dynamic> sample() => {
  ...AdvancedForms.page('درجات تجريبية'),
  'fields': <Map<String,dynamic>>[
    {'id':'grade','label':'الدرجة','type':'number','required':true,'hidden':false,'min':0,'max':100},
    {'id':'group','label':'الشعبة','type':'text','required':true,'hidden':false},
    {'id':'secret','label':'حقل مخفي','type':'text','required':false,'hidden':true},
  ],
  'rows': <Map<String,dynamic>>[
    {'id':'row_one','values':{'grade':45,'group':'أ','secret':'keep'}},
    {'id':'row_two','values':{'grade':98,'group':'أ','secret':'keep2'}},
    {'id':'row_three','values':{'grade':70,'group':'ب','secret':'keep3'}},
  ],
};
void main() {
  test('query matches only selected numeric rows', () {
    final p=sample();
    expect(BatchRecords.matching(p,'grade','lt','٥٠').map((r)=>r['id']), ['row_one']);
    expect(BatchRecords.fields(p).containsKey('secret'), isFalse);
  });
  test('batch calculates without mutating source and retains hidden data', () {
    final p=sample();
    final q=BatchRecords.prepare(p,filter:'grade',comparison:'lt',matchValue:'50',
      target:'grade',action:'add',value:'5');
    expect((q['rows'][0]['values'] as Map)['grade'], 50);
    expect((q['rows'][0]['values'] as Map)['secret'], 'keep');
    expect((q['rows'][1]['values'] as Map)['grade'], 98);
    expect((p['rows'][0]['values'] as Map)['grade'],45);
  });
  test('a failed row cancels the entire batch', () {
    final p=sample();
    expect(()=>BatchRecords.prepare(p,filter:'group',comparison:'eq',matchValue:'أ',
      target:'grade',action:'add',value:'5'),throwsFormatException);
    expect((p['rows'][0]['values'] as Map)['grade'],45);
    expect((p['rows'][1]['values'] as Map)['grade'],98);
  });
  test('AND and OR queries retain original order and avoid duplicates', () {
    final p = sample();
    const conditions = [BatchCondition('grade','lt','٥٠'), BatchCondition('group','eq','أ')];
    expect(BatchRecords.query(p, conditions).map((r) => r['id']), ['row_one']);
    expect(BatchRecords.query(p, conditions, matchAll:false).map((r) => r['id']), ['row_one','row_two']);
    expect((p['rows'][0]['values'] as Map)['grade'],45);
  });
  test('all clauses are validated including hidden fields and empty queries', () {
    final p = sample();
    expect(() => BatchRecords.query(p, []), throwsFormatException);
    expect(() => BatchRecords.query(p, const [
      BatchCondition('group','eq','غير موجود'),
      BatchCondition('secret','eq','keep'),
    ]), throwsFormatException);
    expect(() => BatchRecords.query(p, List.filled(11,const BatchCondition('group','eq','أ'))),
      throwsFormatException);
  });
  test('multi-condition batch only changes selected rows and preserves source', () {
    final p = sample();
    final q = BatchRecords.prepare(p, filter:'group', comparison:'eq', matchValue:'أ',
      additional:const [BatchCondition('grade','lt','50')],
      target:'grade', action:'add', value:'5');
    expect(q['rows'][0]['values']['grade'],50);
    expect(q['rows'][1]['values']['grade'],98);
    expect(q['rows'][2]['values']['grade'],70);
    expect(p['rows'][0]['values']['grade'],45);
  });
  test('reject division by zero and hidden target', () {
    final p=sample();
    for (final action in ['divide','set']) {
      expect(()=>BatchRecords.prepare(p,filter:'grade',comparison:'present',matchValue:'',
        target:action=='divide'?'grade':'secret',action:action,value:'0'),throwsFormatException);
    }
  });
  test('conditional batch fields use visibility per row and per edit', () {
    final p = sample();
    final grade = AdvancedForms.maps(p['fields']).first;
    grade['condition'] = {
      'field': 'group', 'op': 'equals', 'value': 'أ', 'action': 'show',
    };
    final original = AdvancedForms.copy(p);
    AdvancedForms.validatePage(p);
    expect(BatchRecords.fields(p, includeConditional: true).keys,
        contains('grade'));
    expect(BatchRecords.matching(p, 'grade', 'present', '').map((r) => r['id']),
        ['row_one', 'row_two']);
    expect(BatchRecords.matching(p, 'grade', 'eq', '70'), isEmpty);
    final updated = BatchRecords.prepare(p,
      filter: 'grade', comparison: 'lt', matchValue: '50',
      target: 'grade', action: 'add', value: '5');
    expect(AdvancedForms.maps(updated['rows']).map((r) => r['values']['grade']),
        [50, 98, 70]);
    expect(() => BatchRecords.prepare(p,
      filter: 'group', comparison: 'present', matchValue: '',
      target: 'grade', action: 'set', value: '10'), throwsFormatException);
    expect(() => BatchRecords.prepare(p,
      filter: 'grade', comparison: 'lt', matchValue: '50',
      target: 'group', action: 'set', value: 'ب',
      additionalEdits: const [BatchEdit('grade', 'add', '5')]),
      throwsFormatException);
    expect(p, original);
  });
}
