import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';

void main(){
  test('native control history and route validation preserve local appearance',(){
    final route='records/0';
    final c=NativeElementController({},onChanged:(_){},routes:{route:'ملفات التلاميذ'});
    const id='native/questions/site/test';
    c.setStyle(id,{'destination':route,'padding':4,'borderWidth':2});
    expect(AppearanceDesign.readElements(c.snapshot)[id]['destination'],route);
    expect(AppearanceDesign.publicDocument({'elementAppearance':c.snapshot}).containsKey('elementAppearance'),false);
    expect(()=>c.setStyle(id,{'destination':'unknown/route'}),throwsFormatException);
    c.setStyle(id,{'radius':12});
    c.history(false);expect(c.style(id)['destination'],route);
    c.history(true);expect(c.style(id)['radius'],12);
    c.dispose();
  });
  testWidgets('configured navigation replaces only the enabled original button action',(tester)async{
    int original=0;String? navigated;
    const id='native/questions/site/redirect';
    final c=NativeElementController({id:{'destination':'records/0'}},onChanged:(_){},routes:{'records/0':'سجلي'},onNavigate:(s)=>navigated=s);
    await tester.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(id:id,title:'فتح',child:FilledButton(onPressed:()=>original++,child:const Text('فتح'))))))));
    await tester.tap(find.text('فتح'));expect(navigated,'records/0');expect(original,0);
    c.setStyle(id,{});await tester.pumpAndSettle();
    await tester.tap(find.text('فتح'));expect(original,1);
    await tester.pumpWidget(const SizedBox.shrink());c.dispose();
  });
  test('role identifiers are stable and distinguish different control types',(){
    final id=NativeElement.roleId('questions','field','عنوان الامتحان');
    expect(id,NativeElement.roleId('questions','field','عنوان الامتحان'));
    expect(id,isNot(NativeElement.roleId('questions','choice','عنوان الامتحان')));
    expect(id,isNot(NativeElement.roleId('lists','field','عنوان الامتحان')));
    expect(RegExp(r'^native/[A-Za-z0-9_:/-]{1,85}$').hasMatch(id),true);
    final c=NativeElementController({},onChanged:(_){});
    c.setStyle(id,{'background':'#176B59','foreground':'#356BD3','border':'#475569','radius':20});
    expect(AppearanceDesign.readElements(c.snapshot)[id]['background'],'#176B59');
    expect(()=>c.setStyle(id,{'background':'bad'}),throwsFormatException);
    c.dispose();
  });
  test('native overrides validate and preserve card styles; read-only rejects writes',(){
    Map<String,dynamic>? saved;
    final c=NativeElementController({'card_a':{'radius':20}},onChanged:(m){saved=AppearanceDesign.readElements(m);});
    c.setStyle('native/schedule/distribute',{'border':'#176B59','radius':24,'font':16});
    expect(saved!['card_a'],{'radius':20});
    expect(c.style('native/schedule/distribute')['radius'],24);
    expect(()=>c.setStyle('native/schedule/distribute',{'font':99}),throwsFormatException);
    expect(c.style('native/schedule/distribute')['font'],16);
    c.setStyle('native/schedule/distribute',{});
    expect(c.style('native/schedule/distribute'),isEmpty);
    final readOnly=NativeElementController({});
    expect(()=>readOnly.setStyle('native/schedule/distribute',{'radius':15}),throwsStateError);
    c.dispose();readOnly.dispose();
  });
  testWidgets('editing the original button does not run its action; normal tap still runs it',(tester)async{
    int runs=0;Map<String,dynamic>? saved;
    final c=NativeElementController({},onChanged:(m)=>saved=m);
    await tester.pumpWidget(MaterialApp(home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(
      id:'native/schedule/distribute',title:'توزيع',child:FilledButton(onPressed:()=>runs++,child:const Text('توزيع'))))))));
    await tester.tap(find.text('توزيع'));expect(runs,1);
    c.toggle();await tester.pumpAndSettle();
    await tester.tap(find.byKey(const ValueKey('native-edit-native/schedule/distribute')));await tester.pumpAndSettle();
    expect(find.text('تطبيق خصائص العنصر'),findsOneWidget);
    final color=find.byKey(const ValueKey('native-color-border-#176B59'));
    await tester.ensureVisible(color);await tester.pumpAndSettle();
    await tester.tap(color);await tester.pumpAndSettle();
    await tester.tap(find.text('تطبيق خصائص العنصر'));await tester.pumpAndSettle();
    expect(saved!['native/schedule/distribute']['border'],'#176B59');
    expect(runs,1);
    c.toggle();await tester.pumpAndSettle();
    await tester.tap(find.text('توزيع'));expect(runs,2);
    await tester.pumpWidget(const SizedBox.shrink());c.dispose();
  });
}
