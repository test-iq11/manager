import 'dart:convert';
import 'dart:io';
import 'dart:ui' as ui;
import 'package:flutter/rendering.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:madrasati_cards/native_element.dart';
import '../lib/appearance_design.dart';
import '../lib/main.dart' show ManagerMaterialApp;
import '../lib/native_actions.dart';
import '../lib/native_preview/native_section.dart';
import '../lib/native_preview/native_site_catalog.dart';
import '../lib/plan_catalog_contract.dart';

const scopes=['schedule','records','library','lists','questions','khattati','notifications','schoolTools'];
const deviceOnly={'questions/audio','questions/backup','questions/restore','records/pdf','records/docx','records/xlsx','records/print'};
const engineOnly={'schedule/7'};

void phone(WidgetTester t){
  t.view.devicePixelRatio=1;
  t.view.physicalSize=const Size(400,900);
  addTearDown(t.view.resetDevicePixelRatio);
  addTearDown(t.view.resetPhysicalSize);
}

Future<void> capture(WidgetTester t,String name) async {
  final boundary=t.renderObject<RenderRepaintBoundary>(find.byKey(const ValueKey('studio-audit-capture')));
  final image=await t.runAsync(()=>boundary.toImage(pixelRatio:1));
  expect(image,isNotNull);
  try{
    final bytes=await t.runAsync(()=>image!.toByteData(format:ui.ImageByteFormat.png));
    expect(bytes,isNotNull);
    final raw=bytes!.buffer.asUint8List(bytes.offsetInBytes,bytes.lengthInBytes);
    expect(raw.length,greaterThan(1000),reason:name);
    await t.runAsync(()async{
      final dir=await Directory('build/studio-visual-audit').create(recursive:true);
      await File(dir.path+'/'+name+'.png').writeAsBytes(raw,flush:true);
    });
  }finally{image?.dispose();}
}

void main(){
  test('inventory: every source site belongs to a known scope',(){
    expect(nativeSiteCatalog.length,greaterThanOrEqualTo(428));
    expect(nativeRedirectableSites.every(nativeSiteCatalog.containsKey),true);
    expect(nativeSiteCatalog.keys.map((k)=>k.split('/')[1]).toSet(),scopes.toSet());
    for(final e in nativeSiteCatalog.entries){
      expect(RegExp(r'^native/[A-Za-z0-9_:/-]{1,85}$').hasMatch(e.key),true,reason:e.key);
      expect(e.value.trim(),isNotEmpty,reason:e.key);
    }
  });
  for(final scope in scopes){
    test('site-by-site persistence and history: $scope',(){
      final sites=nativeSiteCatalog.keys.where((id)=>id.startsWith('native/$scope/')).toList();
      expect(sites,isNotEmpty);
      for(final id in sites){
        Map<String,dynamic>? draft;
        final c=NativeElementController({},routes:NativeActions.targets,onChanged:(v)=>draft=AppearanceDesign.readElements(v));
        final expected=<String,dynamic>{'background':'#176B59','foreground':'#356BD3','border':'#475569','radius':18,'font':16,'padding':4,'borderWidth':2,
          if(nativeRedirectableSites.contains(id))'destination':'records/0'};
        c.setStyle(id,expected);
        expect(draft![id],expected,reason:id);
        final restored=NativeElementController(AppearanceDesign.readElements(jsonDecode(jsonEncode(draft))),routes:NativeActions.targets,onChanged:(_){});
        expect(restored.style(id),expected,reason:id);
        expect(AppearanceDesign.publicDocument({'elementAppearance':draft}).containsKey('elementAppearance'),false,reason:id);
        c.history(false);expect(c.style(id),isEmpty,reason:id);
        c.history(true);expect(c.style(id),expected,reason:id);
        c.setStyle(id,{});expect(c.style(id),isEmpty,reason:id);
        restored.dispose();c.dispose();
      }
      debugPrint('AUDIT_SITE_CONTRACT $scope ${sites.length} source sites checked');
    });
  }
  test('rejected draft cannot change values or history',(){
    bool reject=false;
    final c=NativeElementController({},onChanged:(m){if(reject)throw const FormatException('rejected');m.clear();});
    const id='native/records/audit';
    c.setStyle(id,{'radius':18});
    expect(c.style(id)['radius'],18);
    reject=true;
    expect(()=>c.setStyle(id,{'radius':20}),throwsFormatException);
    expect(c.style(id)['radius'],18);
    expect(()=>c.history(false),throwsFormatException);
    expect(c.canUndo,true);expect(c.canRedo,false);
    reject=false;
    c.history(false);expect(c.style(id),isEmpty);
    c.dispose();
  });
  for(final dark in [false,true]){
    testWidgets('original form text survives edits, undo and redo: dark=$dark',(t)async{
      phone(t);
      const id='native/records/form_state';
      final c=NativeElementController({},onChanged:(_){});
      await t.pumpWidget(ManagerMaterialApp(dark:dark,home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(id:id,title:'عنوان',longPress:false,child:TextFormField(initialValue:'الأصل')))))));
      final field=find.byType(TextFormField);
      final originalState=t.state(field);
      await t.enterText(field,'نص لم يحفظ بعد');
      c.toggle();await t.pumpAndSettle();
      expect(t.state(field),same(originalState));
      expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'نص لم يحفظ بعد');
      c.setStyle(id,{'background':'#176B59','font':16});
      await t.pumpAndSettle();
      c.history(false);await t.pumpAndSettle();
      c.history(true);await t.pumpAndSettle();
      c.toggle();await t.pumpAndSettle();
      expect(t.state(field),same(originalState));
      expect(t.widget<EditableText>(find.byType(EditableText)).controller.text,'نص لم يحفظ بعد');
      expect(t.takeException(),isNull);
      await t.pumpWidget(const SizedBox.shrink());c.dispose();
    });
    testWidgets('disabled action cannot be activated by a stored redirect: dark=$dark',(t)async{
      phone(t);
      int calls=0;
      final c=NativeElementController({'native/schedule/disabled':{'destination':'records/0'}},routes:NativeActions.targets,onChanged:(_){},onNavigate:(_)=>calls++);
      await t.pumpWidget(ManagerMaterialApp(dark:dark,home:NativeElementScope(controller:c,child:Scaffold(body:Center(child:NativeElement(id:'native/schedule/disabled',title:'زر معطل',child:FilledButton(onPressed:null,child:const Text('زر معطل'))))))));
      await t.tap(find.text('زر معطل'));await t.pumpAndSettle();
      expect(calls,0);
      c.toggle();await t.pumpAndSettle();
      expect(find.byKey(const ValueKey('native-edit-native/schedule/disabled')),findsOneWidget);
      await t.pumpWidget(const SizedBox.shrink());c.dispose();
    });
    for(final scope in scopes){
      testWidgets('original section screen audit $scope dark=$dark',(t)async{
        phone(t);
        List<Map<String,dynamic>>? plans;
        Map<String,dynamic>? library;
        if(scope=='khattati'){
          plans=await t.runAsync(()async=>PlanCatalogContract.parse(await rootBundle.loadString('assets/khattati/catalog.json')));
        }
        if(scope=='library'){
          library=await t.runAsync(()async=>Map<String,dynamic>.from(jsonDecode(await rootBundle.loadString('packages/iraqi_school_library_dual/assets/library_seed.json')) as Map));
        }
        // Real asset and image codec futures must run outside the fake clock.
        // Mount and await the actual screen in one real-async scope; do not
        // substitute a placeholder widget or relax the assertions below.
        await t.runAsync(() async {
          if(scope=='records'){
            rootBundle.evict('packages/sajli/assets/demo.json');
            await rootBundle.loadString('packages/sajli/assets/demo.json');
          }
          if(scope=='lists'){
            rootBundle.evict('assets/qawaemi/templates.json');
            await rootBundle.loadString('assets/qawaemi/templates.json');
            await rootBundle.load('assets/qawaemi/logo.png');
          }
          await t.pumpWidget(RepaintBoundary(key:const ValueKey('studio-audit-capture'),child:ManagerMaterialApp(dark:dark,home:NativeSectionPreview(
            scope:scope,settings:const {},sections:const {},dark:dark,planDraft:plans,libraryDraft:library,
            onElementAppearanceChanged:(_){},
          ))));
          final deadline=DateTime.now().add(const Duration(seconds:15));
          while(DateTime.now().isBefore(deadline)){
            await Future<void>.delayed(const Duration(milliseconds:50));
            await t.pump();
            if(find.byType(NativeElement).evaluate().isNotEmpty||
                find.byType(ErrorWidget).evaluate().isNotEmpty||
                find.textContaining('تعذر فتح المعاينة:').evaluate().isNotEmpty||
                find.textContaining('تعذر فتح التطبيق:').evaluate().isNotEmpty)break;
          }
        });
        await t.pump(const Duration(milliseconds:500));
        expect(find.textContaining('تعذر فتح المعاينة:'),findsNothing,reason:scope);
        expect(find.textContaining('تعذر فتح التطبيق:'),findsNothing,reason:scope);
        expect(find.byType(ErrorWidget),findsNothing,reason:scope);
        expect(t.takeException(),isNull,reason:scope);
        final mounted=t.widgetList<NativeElement>(find.byType(NativeElement)).map((e)=>e.id).toSet();
        expect(mounted,isNotEmpty,reason:'No original editable control rendered: $scope');
        await capture(t,scope+'_'+(dark?'dark':'light')+'_original');
        final scopeWidget=t.widget<NativeElementScope>(find.byType(NativeElementScope).first);
        final editor=scopeWidget.notifier!;
        editor.toggle();await t.pump(const Duration(milliseconds:300));
        expect(t.takeException(),isNull,reason:'Editing: $scope');
        expect(find.byType(ErrorWidget),findsNothing);
        expect(find.byWidgetPredicate((w)=>w is GestureDetector&&w.key is ValueKey<String>&&((w.key as ValueKey<String>).value.startsWith('native-edit-'))),findsWidgets);
        await capture(t,scope+'_'+(dark?'dark':'light')+'_edit');
        editor.toggle();await t.pump(const Duration(milliseconds:300));
        expect(t.takeException(),isNull,reason:'Restored: $scope');
        debugPrint('AUDIT_NATIVE_SCREEN $scope dark=$dark mounted=${mounted.length}');
        await t.pumpWidget(const SizedBox.shrink());await t.pump();
      });
    }
  }
  test('registered routes classified; external plugin routes are not screen-tested',(){
    for(final id in NativeActions.targets.keys){
      final (scope,tool)=NativeActions.parse(id);
      expect(scopes.contains(scope),true);
      expect(tool,isNotEmpty);
    }
    expect({...deviceOnly,...engineOnly}.every(NativeActions.targets.containsKey),true);
    debugPrint('AUDIT_ROUTE_INVENTORY ${NativeActions.targets.length} registered; ${deviceOnly.length} device-only; ${engineOnly.length} engine-only; landing-screen tests do not claim all internal routes');
  });
}
