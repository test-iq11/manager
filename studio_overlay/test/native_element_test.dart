import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';

void main(){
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
    await tester.tap(find.text('أخضر').first);await tester.pumpAndSettle();
    await tester.tap(find.text('تطبيق خصائص العنصر'));await tester.pumpAndSettle();
    expect(saved!['native/schedule/distribute']['border'],'#176B59');
    expect(runs,1);
    c.toggle();await tester.pumpAndSettle();
    await tester.tap(find.text('توزيع'));expect(runs,2);
    await tester.pumpWidget(const SizedBox.shrink());c.dispose();
  });
}
