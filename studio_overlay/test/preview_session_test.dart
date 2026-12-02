import 'dart:convert';
import 'package:flutter_test/flutter_test.dart';
import '../lib/preview_session.dart';
import '../lib/design_contract.dart';
import '../lib/native_actions.dart';
import '../lib/function_config.dart';

Map<String,dynamic> draft()=>{'schema':1,'cards':[
  {'id':'a','title':'جدولي','description':'','color':'#123456','icon':'calendar','target':'schedule','visible':true,'drawer':true},
  {'id':'b','title':'سجلي','description':'','color':'#123456','icon':'users','target':'records','visible':true,'drawer':true}],
  'options':{'hero':true,'day':true,'metrics':true,'shortcuts':true,'descriptions':true,'decoration':true,'compact':false,'radius':20},
  'sections':<String,dynamic>{},'customPages':<String,dynamic>{}};
void main(){
  test('validated transactions are isolated, undoable and redoable',(){
    final source=draft(),s=DraftSession(source);
    final next=s.document;
    (next['cards'][0] as Map)['title']='اسم جديد';
    expect(s.apply(next),true);
    expect(source['cards'][0]['title'],'جدولي');
    expect(s.document['cards'][0]['title'],'اسم جديد');
    s.undo();expect(s.document['cards'][0]['title'],'جدولي');
    s.redo();expect(s.document['cards'][0]['title'],'اسم جديد');
    s.undo();
    final branch=s.document;(branch['cards'][0] as Map)['title']='بديل';
    s.apply(branch);expect(s.canRedo,false);
  });
  test('invalid draft is rejected without affecting history',(){
    final s=DraftSession(draft()),before=jsonEncode(s.document);
    final invalid=s.document;invalid['cards'][0]['target']='unregistered';
    expect(()=>s.apply(invalid),throwsFormatException);
    expect(jsonEncode(s.document),before);expect(s.canUndo,false);
  });
  test('duplicate retains original route, new identity and independent drawer state',(){
    final session=DraftSession(draft()),d=session.document;DraftElements.duplicate(d,'home','a');
    final rows=d['cards'] as List;
    expect(rows[1]['target'],'schedule');expect(rows[1]['id'],isNot('a'));
    expect(rows[1]['drawer'],false);expect(rows[0]['drawer'],true);
    DraftElements.move(d,'home',1,3);
    expect(rows.last['target'],'schedule');
    DesignContract.parse(jsonEncode(d));
    expect(session.apply(d),true);
    session.undo();expect((session.document['cards'] as List).length,2);
    session.redo();expect((session.document['cards'] as List).length,3);
  });
  test('card replacement preserves scope and invalid duplicate identities fail',(){
    final session=DraftSession(draft()),d=session.document;final row=DraftElements.clone(d['cards'][0] as Map);
    row['target']='questions';DraftElements.replace(d,row);
    expect(d['cards'][0]['target'],'questions');
    expect(d['cards'][1]['target'],'records');
    expect(session.apply(d),true);
    expect(session.document['cards'][0]['target'],'questions');
    (d['cards'] as List).add(DraftElements.clone(row));
    expect(()=>DraftElements.replace(d,row),throwsFormatException);
  });
  test('inventory covers registered entries without invented executable routes',(){
    final rows=StudioEntry.inventory({});
    final keys=rows.map((e)=>e.key).toSet();
    expect(keys.length,rows.length);
    expect(rows.where((e)=>e.native).map((e)=>e.key).toSet(),NativeActions.targets.keys.toSet());
    for(final scope in FunctionConfig.registry.keys){
      for(final id in FunctionConfig.registry[scope]!.keys){expect(keys,contains('$scope/$id'));}
    }
    final hidden=StudioEntry.inventory({'schedule':{'native':false}});
    expect(hidden.where((e)=>e.scope=='schedule').every((e)=>!e.enabled),true);
  });
}
