from pathlib import Path
import hashlib,re
root=Path.cwd()
hashes={'lib/main.dart':'59fc45e8f4c9952d2e9cf8b7fc49b811681381fec9794d9b348ee88a8b583835','lib/editor.dart':'d195d97fe858d30180334c31e5ecf65e0d71ebefa302d6a570029363f86d985d','lib/engine.dart':'1ffa9097664391427caefb81abe5aece7c65b82f9b0b071bfbbe2e0d8d2747d8','lib/design.dart':'9f18fc8bad55b69211a06ca969b13842820ece98b8cc561aae2d38e164ce9dc8','pubspec.yaml':'497dc1fb7793b945685c6e0108e12ccebd970f33d65c487b9214d81603c1966c','test/engine_test.dart':'aa0f2d54432958e24f036f544a9be103fdeb291ff162e2a99c9abfbe7bcfb5ef','test/studio_flow_test.dart':'a896a2c36af02ba6351f1e789b098a6b6ad01e95cf48ef7130c909de79974938'}
for f,d in hashes.items():
    assert hashlib.sha256((root/f).read_bytes()).hexdigest()==d,('Unexpected base',f)
def replace(s,a,b):
    assert s.count(a)==1,('Expected exactly one source fragment',a[:150],s.count(a))
    return s.replace(a,b)
def line(s,prefix,new):
    found=[l for l in s.splitlines() if l.startswith(prefix)]
    assert len(found)==1,(prefix,len(found))
    return replace(s,found[0],new)
def write(f,s):
    (root/f).write_text(s)
    print('Updated',f,hashlib.sha256(s.encode()).hexdigest())
s=(root/'lib/main.dart').read_text()
s=replace(s,"WidgetsFlutterBinding.ensureInitialized();runApp", "WidgetsFlutterBinding.ensureInitialized();WidgetsBinding.instance.imageCache.maximumSizeBytes=48*1024*1024;runApp")
s=replace(s,"final dropped=<Uint8List>[];","final dropped=<Uint8List>[];\n  String archiveQuery='';\n  Future<void> thumbnailTail=Future<void>.value();")
s=line(s,"  Future<Uint8List> small(",'''  Future<Uint8List> small(String id){
    final existing=thumbs[id];if(existing!=null)return existing;
    if(thumbs.length>=30)thumbs.remove(thumbs.keys.first);
    final result=thumbnailTail.then((_)async=>compute(thumbnail,await v.image(id)));
    thumbnailTail=result.then<void>((_) {},onError:(Object _,StackTrace __){});
    thumbs[id]=result;return result;
  }''')
s=replace(s,"Future<void> camera()async","Future<void> camera({bool crop=true})async")
s=replace(s,"await addSource(await file.readAsBytes(),crop:true)","await addSource(await file.readAsBytes(),crop:crop)")
s=replace(s,"  Future<void> recoverCapture()",'''  Future<void> scanOptions() async {
    var limit=qualityLimit;var edges=autoEdges;var crop=true;
    final start=await showModalBottomSheet<bool>(context:context,showDragHandle:true,isScrollControlled:true,builder:(c)=>StatefulBuilder(builder:(ctx,update)=>SafeArea(child:SingleChildScrollView(padding:const EdgeInsets.fromLTRB(20,0,20,20),child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('خيارات المسح السريع',style:TextStyle(fontSize:21,fontWeight:FontWeight.bold)),
      const SizedBox(height:12),const Text('جودة الالتقاط'),
      Wrap(spacing:8,children:[for(final option in const [(1600,'سريع'),(3000,'متوازن'),(4200,'دقة عالية')])ChoiceChip(label:Text(option.$2),selected:limit==option.$1,onSelected:(_)=>update(()=>limit=option.$1))]),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('فتح محرر القص بعد الالتقاط'),value:crop,onChanged:(x)=>update(()=>crop=x)),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('اكتشاف الحواف تلقائياً'),value:edges,onChanged:crop?(x)=>update(()=>edges=x):null),
      const Text('تظهر معاينة خفيفة أولاً، وتجهز الصورة النهائية عند الاعتماد.'),
      const SizedBox(height:16),FilledButton.icon(onPressed:()=>Navigator.pop(c,true),icon:const Icon(Icons.camera_alt_outlined),label:const Text('التقاط الصورة'))
    ])))));
    if(start!=true||!mounted)return;
    setState((){qualityLimit=limit;autoEdges=edges;tab=1;});
    await persistOptions();if(mounted)await camera(crop:crop);
  }
  Future<void> recoverCapture()''')
s=replace(s,"work(()async{setState(()=>tab=1);await camera();}),height:176","work(scanOptions),height:176")
s=replace(s,"void go(int i){if(!busy)setState(()=>tab=i);}","void go(int i){if(!busy)setState((){if(tab!=i&&i==3)archiveQuery='';tab=i;});}")
s=replace(s,"const SizedBox(height:10),SizedBox(height:120","const SectionTitle('أدوات التحرير'),SizedBox(height:120")
s=replace(s,"const SizedBox(height:10),Row(children:[Expanded(child:bento('القوالب'","const SectionTitle('القوالب والطباعة'),Row(children:[Expanded(child:bento('القوالب'")
s=replace(s,"Widget homePreview(){final paper=p.paper;return SizedBox(width:94","Widget homePreview({Project? project,double width=94}){final current=project??p;final paper=current.paper;return SizedBox(width:width")
s=replace(s,"for(final a in p.layout.where((a)=>a.page==0))","for(final a in current.layout.where((a)=>a.page==0))")
s=line(s,"  Widget gallery()=>",'''  Widget gallery()=>CustomScrollView(slivers:[
    SliverPadding(padding:const EdgeInsets.all(16),sliver:SliverToBoxAdapter(child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('معالجة كل مستمسك على حدة',style:TextStyle(fontSize:15)),
      const SizedBox(height:12),Row(children:[
        Expanded(child:WorkButton('قص واستيراد',Icons.crop,work(()=>importFiles(true)),primary:true)),
        const SizedBox(width:8),Expanded(child:WorkButton('تصوير',Icons.camera_alt_outlined,work(scanOptions))),
        const SizedBox(width:8),Expanded(child:WorkButton('إضافة مباشرة',Icons.image_outlined,work(()=>importFiles(false))))
      ]),SectionTitle('مستمسكات المشروع · '+p.pieces.length.toString()),
      if(p.pieces.isEmpty)Card(child:Padding(padding:const EdgeInsets.all(24),child:Column(children:[const Icon(Icons.collections_outlined,size:44),const SizedBox(height:12),const Text('لا توجد صور بعد.'),const SizedBox(height:8),FilledButton.icon(onPressed:work(addMenu),icon:const Icon(Icons.add),label:const Text('إضافة مستمسكات'))])))
    ]))),
    SliverPadding(padding:const EdgeInsets.fromLTRB(16,0,16,16),sliver:SliverGrid(delegate:SliverChildBuilderDelegate((c,i){
      final a=p.pieces[i];
      return Card(child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
        Expanded(child:ClipRRect(borderRadius:BorderRadius.circular(12),child:ColoredBox(color:workSurface(context),child:FutureBuilder<Uint8List>(future:small(a.result),builder:(c,s)=>s.hasData?Image.memory(s.data!,fit:BoxFit.contain):s.hasError?const Icon(Icons.broken_image):const Center(child:CircularProgressIndicator()))))),
        const SizedBox(height:6),Text('مستمسك '+(i+1).toString(),style:const TextStyle(fontWeight:FontWeight.bold)),
        Text(a.w.toStringAsFixed(1)+' × '+a.h.toStringAsFixed(1)+' ملم',style:const TextStyle(fontSize:11)),
        Row(children:[
          Expanded(child:IconButton(tooltip:'قص',onPressed:work(()=>edit(a)),icon:const Icon(Icons.crop))),
          Expanded(child:IconButton(tooltip:'تحسين',onPressed:work(()=>edit(a,adjust:true)),icon:const Icon(Icons.tune))),
          Expanded(child:IconButton(tooltip:'عرض في الورقة',onPressed:busy?null:()=>setState((){selected=a.id;page=p.layout.firstWhere((x)=>x.piece.id==a.id).page;tab=1;}),icon:const Icon(Icons.description_outlined)))
        ])
      ])));
    },childCount:p.pieces.length),gridDelegate:const SliverGridDelegateWithMaxCrossAxisExtent(maxCrossAxisExtent:215,mainAxisExtent:215,crossAxisSpacing:10,mainAxisSpacing:10)))
  ]);''')
s=replace(s,"const SectionTitle('معاينة الطباعة'),preview()","const SectionTitle('معاينة الطباعة'),Card(child:Padding(padding:const EdgeInsets.all(16),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[Text(p.paper.size+' · '+(p.paper.landscape?'أفقي':'عمودي'),style:const TextStyle(fontSize:20,fontWeight:FontWeight.bold)),Text(p.pageCount.toString()+' صفحة · 300 DPI · '+(p.paper.fullPage?'ورقة كاملة':'مستمسكات')),const SizedBox(height:8),const Text('اختر الحجم الفعلي 100% في إعدادات الطابعة.')] ))),const SizedBox(height:10),preview()")
s=replace(s,"const SectionTitle('المشاريع المحفوظة'),for(final a in archives)","const SectionTitle('المشاريع المحفوظة'),TextField(onChanged:(q)=>setState(()=>archiveQuery=q),decoration:const InputDecoration(prefixIcon:Icon(Icons.search),hintText:'البحث في المشاريع')),const SizedBox(height:12),if(!archives.any((a)=>a.name.toLowerCase().contains(archiveQuery.trim().toLowerCase())))const Text('لا توجد مشاريع مطابقة.'),for(final a in archives.where((a)=>a.name.toLowerCase().contains(archiveQuery.trim().toLowerCase())))")
s=replace(s,"leading:Icon(a.id==p.id?Icons.folder_open:Icons.folder_outlined),title:Text(a.name)","leading:homePreview(project:a,width:35),title:Text(a.name)")
s=line(s,"  Widget templates()=>",'''  Widget templateCard(String title,double w,double h,Color color,VoidCallback? tap){
    return Card(child:InkWell(borderRadius:BorderRadius.circular(20),onTap:tap,child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Expanded(child:Center(child:AspectRatio(aspectRatio:w/h,child:DecoratedBox(decoration:BoxDecoration(color:color.withValues(alpha:.18),border:Border.all(color:color),borderRadius:BorderRadius.circular(8)),child:Center(child:Icon(w/h>1.2?Icons.badge_outlined:Icons.description_outlined,color:color,size:32)))))),
      const SizedBox(height:8),Text(title,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontWeight:FontWeight.bold)),
      Text(w.toString()+' × '+h.toString()+' ملم',style:const TextStyle(fontSize:11))
    ]))));
  }
  Widget templates()=>ListView(padding:const EdgeInsets.all(16),children:[
    const SectionTitle('قوالب المستمسكات'),
    const Card(child:Padding(padding:EdgeInsets.all(14),child:Text('اختر القياس المناسب ثم راجع الأبعاد قبل الطباعة. قياسات السكن والتموينية تقديرية وقابلة للتعديل.'))),
    const SizedBox(height:12),panel(title:'الورقة كاملة',icon:Icons.description_outlined,color:Colors.teal,subtitle:'صورة واحدة لكل صفحة',onTap:()=>run(fullPage)),
    const SizedBox(height:12),GridView.builder(shrinkWrap:true,physics:const NeverScrollableScrollPhysics(),itemCount:presets.length,gridDelegate:const SliverGridDelegateWithMaxCrossAxisExtent(maxCrossAxisExtent:215,mainAxisExtent:176,crossAxisSpacing:10,mainAxisSpacing:10),itemBuilder:(c,i){
      final e=presets.entries.elementAt(i);
      final color=const [Color(0xff21856e),Color(0xff5269bc),Color(0xff9163be),Color(0xffa77a3b)][i%4];
      return templateCard(e.key,e.value[0],e.value[1],color,work(()async{await configure(preset:e.value);if(mounted)setState(()=>tab=1);}));
    })
  ]);''')
s=replace(s,"children:[const SectionTitle('سرعة المعالجة'),DropdownButtonFormField<int>","children:[const SectionTitle('المظهر'),Card(child:ListTile(leading:Icon(Theme.of(context).brightness==Brightness.dark?Icons.dark_mode_outlined:Icons.light_mode_outlined),title:Text(Theme.of(context).brightness==Brightness.dark?'الوضع الداكن':'الوضع الفاتح'),trailing:const Icon(Icons.swap_horiz),onTap:widget.onTheme)),const SectionTitle('سرعة المعالجة'),DropdownButtonFormField<int>")
# Correct preview settings without removing original functions.
s=s.replace("color.withOpacity(.13)","color.withValues(alpha:.13)")
s=re.sub(r'(DropdownButtonFormField<[^>]+>\()value:',r'\1initialValue:',s)
s=replace(s,"  Future<void> addSource(Uint8List input",'''  Future<String> storePiece(Uint8List source,Uint8List result,EditSpec spec,{String? existingSource})async{
    final staged=<String>[];
    try{
      final sourceId=existingSource??await v.putImage(source);
      if(existingSource==null)staged.add(sourceId);
      final same=identical(source,result);
      final resultId=same?sourceId:await v.putImage(result);
      if(!same)staged.add(resultId);
      final a=newPiece(sourceId,resultId,spec);
      await commit(p.copy(pieces:[...p.pieces,a]));
      if(mounted)setState((){selected=a.id;page=p.layout.firstWhere((x)=>x.piece.id==a.id).page;});
      return sourceId;
    }catch(_){
      for(final id in staged){try{await v.removeImage(id);}catch(_){}}
      rethrow;
    }
  }
  Future<void> addSource(Uint8List input''')
s=replace(s,"final id=await v.putImage(bytes);final a=newPiece(id,id,const EditSpec());await commit(p.copy(pieces:[...p.pieces,a]));setState((){selected=a.id;page=p.layout.firstWhere((x)=>x.piece.id==a.id).page;});return;","await storePiece(bytes,bytes,const EditSpec());return;")
s=replace(s,"final sourceId=src??await v.putImage(bytes);src=sourceId;final result=await v.putImage(r.bytes);final a=newPiece(sourceId,result,r.spec);await commit(p.copy(pieces:[...p.pieces,a]));setState((){selected=a.id;page=p.layout.firstWhere((x)=>x.piece.id==a.id).page;});","src=await storePiece(bytes,r.bytes,r.spec,existingSource:src);")
s=replace(s,"final id=await v.putImage(out);await replace(a.copy(result:id,edit:spec));","final id=await v.putImage(out);try{await replace(a.copy(result:id,edit:spec));}catch(_){try{await v.removeImage(id);}catch(_){}rethrow;}")
s=replace(s,"if(choice==null)return;setState(()=>tab=1);","if(choice==null||!mounted)return;setState(()=>tab=1);")
s=replace(s,"if(id!=null){setState(()=>selected=id);await edit(item!,adjust:adjust);}","if(id!=null&&mounted){setState(()=>selected=id);await edit(item!,adjust:adjust);}")
s=replace(s,"if(id==null)return;setState((){selected=id;page=p.layout.firstWhere((a)=>a.piece.id==id).page;});","if(id==null||!mounted)return;setState((){selected=id;page=p.layout.firstWhere((a)=>a.piece.id==id).page;});")
s=replace(s,"  Widget printCenter()=>",'''  Future<void> calibrateMeasured()async{
    if(p.paper.fullPage){toast('في وضع الورقة الكاملة اطبع بالحجم الفعلي 100% دون معايرة المستمسكات.');return;}
    final x=TextEditingController(text:'100'),y=TextEditingController(text:'100');
    final measured=await showDialog<List<double>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update){
      final sx=calibrationScale(parseNum(x.text)),sy=calibrationScale(parseNum(y.text));
      return AlertDialog(title:const Text('تصحيح قياس الطابعة'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        const Text('اطبع ورقة المعايرة بالحجم الفعلي، ثم قس مربع 100 ملم وأدخل القياسين.'),
        const SizedBox(height:12),TextField(controller:x,onChanged:(_)=>update((){}),keyboardType:const TextInputType.numberWithOptions(decimal:true),decoration:const InputDecoration(labelText:'العرض المطبوع (ملم)')),
        const SizedBox(height:10),TextField(controller:y,onChanged:(_)=>update((){}),keyboardType:const TextInputType.numberWithOptions(decimal:true),decoration:const InputDecoration(labelText:'الارتفاع المطبوع (ملم)')),
        const SizedBox(height:10),Text(sx==null||sy==null?'أدخل قياسين يحققان نسبة معايرة بين 80% و120%.':'المعايرة: '+(sx*100).toStringAsFixed(2)+'% × '+(sy*100).toStringAsFixed(2)+'%')
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:sx==null||sy==null?null:()=>Navigator.pop(ctx,[sx,sy]),child:const Text('تطبيق المعايرة'))]);
    }));
    x.dispose();y.dispose();if(measured==null||!mounted)return;
    await changePaper(p.paper.copy(scaleX:measured[0],scaleY:measured[1]));toast('تم تطبيق المعايرة');
  }
  Widget printCenter()=>''')
s=replace(s,"label:const Text('ورقة المعايرة')),const Text('اختر الحجم الحقيقي","label:const Text('ورقة المعايرة')),OutlinedButton.icon(onPressed:work(calibrateMeasured),icon:const Icon(Icons.rule),label:const Text('تصحيح قياس الطابعة')),const Text('اختر الحجم الحقيقي")
s=replace(s,"double? parseNum(String input)","double? calibrationScale(double? measured){if(measured==null||!measured.isFinite||measured<=0)return null;final factor=100/measured;return factor>=.8&&factor<=1.2?factor:null;}\ndouble? parseNum(String input)")
write('lib/main.dart',s)
s=(root/'lib/engine.dart').read_text()
s=replace(s,"Uint8List processImage(ProcessRequest request){\n  final e=request.edit,q=e.quad;\n  if(q.length==8 && List.generate(8,(i)=>q[i]==fullQuad[i]).every((v)=>v) && e.angle%360==0 && e.brightness==1 && e.contrast==1 && e.sharpness==0 && e.denoise==0 && !e.gray && !e.mono && !e.shadow){",'''bool isIdentityEdit(EditSpec e)=>e.quad.length==8 && List.generate(8,(i)=>e.quad[i]==fullQuad[i]).every((v)=>v) && e.angle%360==0 && e.brightness==1 && e.contrast==1 && e.sharpness==0 && e.denoise==0 && !e.gray && !e.mono && !e.shadow;
Uint8List processImage(ProcessRequest request){
  final e=request.edit,q=e.quad;
  if(isIdentityEdit(e)){''')
write('lib/engine.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,"import 'engine.dart';","import 'engine.dart';\nimport 'design.dart';")
s=replace(s,"final data=await compute(processImage,ProcessRequest(finish?(normalized??widget.source):thumb!,spec));","final data=finish&&normalized!=null&&isIdentityEdit(spec)?normalized!:await compute(processImage,ProcessRequest(finish?(normalized??widget.source):thumb!,spec));")
s=replace(s,"child:Container(color:const Color(0xff242b33),padding:const EdgeInsets.all(14),child:img==null?const Center(child:CircularProgressIndicator())","child:Container(margin:const EdgeInsets.all(12),decoration:BoxDecoration(color:workSurface(context),borderRadius:BorderRadius.circular(20)),padding:const EdgeInsets.all(14),child:img==null?(error==null?const Center(child:CircularProgressIndicator()):Center(child:OutlinedButton.icon(onPressed:()=>Navigator.pop(context),icon:const Icon(Icons.arrow_back),label:const Text('العودة واختيار صورة أخرى'))))")
s=replace(s,"onPanStart:busy?null:(d)=>start(d,s),onPanUpdate:busy?null:(d)=>update(d,s)","onPanStart:busy||widget.adjustOnly?null:(d)=>start(d,s),onPanUpdate:busy||widget.adjustOnly?null:(d)=>update(d,s)")
s=replace(s,"label:Text(widget.adjustOnly?'تحديث المعاينة':showPreview?'تحرير':'معاينة'))]","label:Text(widget.adjustOnly?'تحديث المعاينة':showPreview?'تحرير':'معاينة')),if(widget.adjustOnly)OutlinedButton.icon(onPressed:busy||preview==null?null:()=>setState(()=>showPreview=!showPreview),icon:const Icon(Icons.compare),label:Text(showPreview?'عرض الأصل':'عرض النتيجة'))]")
s=replace(s,"showPreview&&preview!=null?Center(child:Image.memory(preview!,fit:BoxFit.contain)):LayoutBuilder","showPreview&&preview!=null?Center(child:Image.memory(preview!,fit:BoxFit.contain)):widget.adjustOnly?Center(child:RawImage(image:img,fit:BoxFit.contain)):LayoutBuilder")
s=s.replace("Colors.greenAccent.withOpacity(.25)","Colors.greenAccent.withValues(alpha:.25)")
write('lib/editor.dart',s)
s=(root/'lib/design.dart').read_text()
s=re.sub(r'\.withOpacity\(([^()]+)\)',r'.withValues(alpha:\1)',s)
write('lib/design.dart',s)
s=(root/'pubspec.yaml').read_text();write('pubspec.yaml',replace(s,'version: 1.2.2+6','version: 1.2.3+7'))
s=(root/'test/engine_test.dart').read_text()
s=replace(s,"void main(){",'''void main(){
  test('Identity edit fast path never skips filters or crop',(){
    expect(isIdentityEdit(const EditSpec()),isTrue);
    expect(isIdentityEdit(const EditSpec(angle:90)),isFalse);
    expect(isIdentityEdit(const EditSpec(gray:true)),isFalse);
    expect(isIdentityEdit(const EditSpec(brightness:1.1)),isFalse);
    expect(isIdentityEdit(const EditSpec(quad:[.1,.1,.9,.1,.9,.9,.1,.9])),isFalse);
  });''')
write('test/engine_test.dart',s)
s=(root/'test/studio_flow_test.dart').read_text()
s=replace(s,"void main(){",'''void main(){
  test('Measured calibration is bounded and correctly inverted',(){
    expect(calibrationScale(98),closeTo(100/98,1e-8));
    expect(calibrationScale(100),1);
    expect(calibrationScale(0),isNull);
    expect(calibrationScale(60),isNull);
    expect(calibrationScale(200),isNull);
  });
  testWidgets('Quick scan options are real controls and cancel safely',(tester)async{
    await tester.binding.setSurfaceSize(const Size(390,844));addTearDown(()=>tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(app(MemoryVault(),Brightness.dark));await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('المسح السريع'));await tester.tap(find.text('المسح السريع'));await tester.pumpAndSettle();
    expect(find.text('خيارات المسح السريع'),findsOneWidget);expect(find.text('دقة عالية'),findsOneWidget);
    await tester.tap(find.text('دقة عالية'));await tester.pumpAndSettle();
    expect(tester.widget<ChoiceChip>(find.ancestor(of:find.text('دقة عالية'),matching:find.byType(ChoiceChip))).selected,isTrue);
    expect(tester.takeException(),isNull);
    await tester.tapAt(const Offset(12,70));await tester.pumpAndSettle();expect(find.text('خيارات المسح السريع'),findsNothing);
    await tester.pumpWidget(const SizedBox.shrink());
  });
  testWidgets('Archive search filters actual projects',(tester)async{
    await tester.binding.setSurfaceSize(const Size(390,844));addTearDown(()=>tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(app(MemoryVault(),Brightness.light));await tester.pumpAndSettle();
    await tester.tap(nav('المشاريع'));await tester.pumpAndSettle();
    final field=find.byType(TextField);await tester.ensureVisible(field);await tester.enterText(field,'nonexistent');await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('لا توجد مشاريع مطابقة.'));expect(find.text('لا توجد مشاريع مطابقة.'),findsOneWidget);
    await tester.enterText(field,'');await tester.pumpAndSettle();expect(find.text('لا توجد مشاريع مطابقة.'),findsNothing);
    expect(tester.takeException(),isNull);
    await tester.pumpWidget(const SizedBox.shrink());
  });
  testWidgets('Template grid has full page and actual dimensions',(tester)async{
    await tester.binding.setSurfaceSize(const Size(390,844));addTearDown(()=>tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(app(MemoryVault(),Brightness.dark));await tester.pumpAndSettle();
    await tester.ensureVisible(find.text('القوالب'));await tester.tap(find.text('القوالب'));await tester.pumpAndSettle();
    expect(find.text('قوالب المستمسكات'),findsOneWidget);expect(find.text('الورقة كاملة'),findsOneWidget);
    expect(find.text('85.6 × 54.0 ملم'),findsWidgets);expect(tester.takeException(),isNull);
    await tester.pumpWidget(const SizedBox.shrink());
  });''')
write('test/studio_flow_test.dart',s)

# Remove obsolete deprecation suppression after migrating the affected calls.
p=root/'analysis_options.yaml'
a=p.read_text()
assert hashlib.sha256(p.read_bytes()).hexdigest()=='60070721e378ad90960845967644eec0aed9a5c5213161f7112b8785f5965d4d'
write('analysis_options.yaml',replace(a,'    deprecated_member_use: ignore\n',''))
