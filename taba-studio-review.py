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
s=replace(s,"WidgetsFlutterBinding.ensureInitialized();runApp", "WidgetsFlutterBinding.ensureInitialized();PaintingBinding.instance.imageCache.maximumSizeBytes=48*1024*1024;runApp")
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

# User-reported fixes: keep the home independent, reduce preview work and add real scan modes.
s=(root/'lib/main.dart').read_text()
s=replace(s,"import 'dart:io';","import 'dart:io';\nimport 'dart:ui' as ui;")
s=replace(s,"const SizedBox(width:10),homePreview()","const SizedBox(width:10),const ExcludeSemantics(child:Icon(Icons.document_scanner_outlined,color:Colors.white70,size:62))")
s=replace(s,"Text(p.name,maxLines:1,overflow:TextOverflow.ellipsis,style:const TextStyle(color:Colors.white)),Text('\${p.pieces.length} مستمسك · \${p.pageCount} صفحة · \${p.paper.size}',style:const TextStyle(color:Colors.white70,fontSize:12))".replace(r'\$','$'),"const Text('مسح المستمسكات وتجهيز الطباعة',style:TextStyle(color:Colors.white70,fontSize:13))")
# Native codec decodes a bounded preview instead of Dart decoding and re-encoding the full scan.
s=replace(s,"compute(thumbnail,await v.image(id))","sheetThumbnail(await v.image(id))")
s=replace(s,"Project get p=>project!;Vault get v=>vault!;","""Project get p=>project!;Vault get v=>vault!;
  Project? _layoutOwner;
  List<Placement> _cachedLayout=const [];
  List<Placement> get visibleLayout {
    if(!identical(_layoutOwner,p)){_layoutOwner=p;_cachedLayout=p.layout;}
    return _cachedLayout;
  }
  Future<Uint8List> sheetThumbnail(Uint8List bytes)async{
    final buffer=await ui.ImmutableBuffer.fromUint8List(bytes);
    ui.ImageDescriptor? descriptor;ui.Codec? codec;ui.Image? image;
    try{
      descriptor=await ui.ImageDescriptor.encoded(buffer);
      final ratio=math.min(1.0,640/math.max(descriptor.width,descriptor.height));
      codec=await descriptor.instantiateCodec(targetWidth:math.max(1,(descriptor.width*ratio).round()),targetHeight:math.max(1,(descriptor.height*ratio).round()));
      image=(await codec.getNextFrame()).image;
      final data=await image.toByteData(format:ui.ImageByteFormat.png);
      if(data==null)throw StateError('تعذر إنشاء المعاينة');
      return data.buffer.asUint8List(data.offsetInBytes,data.lengthInBytes);
    }finally{image?.dispose();codec?.dispose();descriptor?.dispose();buffer.dispose();}
  }""")
s=replace(s,"final list=p.layout.where((a)=>a.page==page).toList();","final list=visibleLayout.where((a)=>a.page==page).toList();")
s=replace(s,"final placement=a==null?null:p.layout.firstWhere","final placement=a==null?null:visibleLayout.firstWhere")
s=replace(s,"  Widget action(String label,IconData icon,VoidCallback? callback)=>OutlinedButton.icon(onPressed:busy?null:callback,icon:Icon(icon,size:19),label:Text(label));","""  Widget action(String label,IconData icon,VoidCallback? callback){
    final color=label.contains('حذف')?const Color(0xffb74b54):label.contains('صفحة')||label.contains('ورقة')?const Color(0xff287d89):label.contains('تراجع')||label.contains('إعادة')?const Color(0xff5269bc):label.contains('تدوير')||label.contains('قلب')?const Color(0xff9163be):const Color(0xff21856e);
    final enabled=!busy&&callback!=null;
    return SizedBox(width:132,height:108,child:Opacity(opacity:enabled?1:.45,child:ToolCard(title:label,icon:icon,color:color,onTap:enabled?callback:null)));
  }""")
s=replace(s,"return Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Wrap(spacing:6,runSpacing:4,children:[action('ورقة ومقاسات'","return Column(crossAxisAlignment:CrossAxisAlignment.start,children:[const SectionTitle('الورقة والتراجع'),Wrap(spacing:8,runSpacing:8,children:[action('ورقة ومقاسات'")
s=replace(s,"Text('أدوات المستمسك المحدد',style:Theme.of(context).textTheme.titleSmall),Wrap(spacing:6,runSpacing:4","const SectionTitle('أدوات المستمسك المحدد'),Wrap(spacing:8,runSpacing:8")
s=replace(s,"action('تحرير وقص',Icons.crop,()=>run(()=>edit(a))),","action('تحرير وقص',Icons.crop,()=>run(()=>edit(a))),action('إزالة الظلال',Icons.wb_sunny_outlined,()=>run(()=>edit(a,adjust:true))),")
s=replace(s,"child:const Chip(avatar:Icon(Icons.align_horizontal_center),label:Text('محاذاة'))","child:const SizedBox(width:132,height:108,child:ToolCard(title:'محاذاة',icon:Icons.align_horizontal_center,color:Color(0xff896b36)))")
s=replace(s,"builder:(c)=>SafeArea(child:SingleChildScrollView(padding:const EdgeInsets.all(16),child:toolbar()))","isScrollControlled:true,builder:(c)=>SafeArea(child:FractionallySizedBox(heightFactor:.80,child:SingleChildScrollView(padding:const EdgeInsets.all(16),child:toolbar())))")
# Retain all old entry points, but make the scanner picker available from Add and gallery.
s=replace(s,"case 'camera':await camera();break;","case 'camera':await scanOptions();break;")
start=s.index("  Future<void> scanOptions() async {")
end=s.index("  Future<void> recoverCapture()",start)
s=s[:start]+'''  Future<void> scanOptions() async {
    var mode=ScanMode.document;
    var limit=qualityLimit;var edges=autoEdges;var crop=true;
    final start=await showModalBottomSheet<bool>(context:context,showDragHandle:true,isScrollControlled:true,builder:(c)=>StatefulBuilder(builder:(ctx,update)=>SafeArea(child:FractionallySizedBox(heightFactor:.85,child:ListView(padding:const EdgeInsets.fromLTRB(16,0,16,20),children:[
      const SectionTitle('خيارات المسح السريع'),
      const Text('اختر نوع المستند؛ لكل وضع إعداد معالجة مناسب.'),
      const SizedBox(height:8),
      LayoutBuilder(builder:(ctx,box)=>Wrap(spacing:8,runSpacing:8,children:[for(final m in ScanMode.values.where((m)=>m!=ScanMode.original))
        SizedBox(width:(box.maxWidth-8)/2,height:88,child:Material(color:mode==m?Theme.of(ctx).colorScheme.primaryContainer:Theme.of(ctx).colorScheme.surface,shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(16),side:BorderSide(color:mode==m?Theme.of(ctx).colorScheme.primary:Theme.of(ctx).colorScheme.outlineVariant)),child:InkWell(borderRadius:BorderRadius.circular(16),onTap:()=>update((){mode=m;crop=m!=ScanMode.photo;edges=m!=ScanMode.book&&m!=ScanMode.photo;if(m==ScanMode.hd)limit=4200;}),child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,mainAxisAlignment:MainAxisAlignment.center,children:[Row(children:[Icon(scanIcon(m),size:22,color:Theme.of(ctx).colorScheme.primary),const Spacer(),if(mode==m)const Icon(Icons.check_circle,size:18)]),const SizedBox(height:4),Text(scanTitle(m),maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontWeight:FontWeight.bold))])))))
      ])),
      const SizedBox(height:8),Text(scanHint(mode)),
      const SectionTitle('جودة الالتقاط'),
      Wrap(spacing:8,children:[for(final option in const [(1600,'سريع'),(3000,'متوازن'),(4200,'دقة عالية')])ChoiceChip(label:Text(option.$2),selected:limit==option.$1,onSelected:(_)=>update(()=>limit=option.$1))]),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('فتح محرر القص بعد الالتقاط'),value:crop,onChanged:mode==ScanMode.book?null:(x)=>update(()=>crop=x)),
      SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('اكتشاف الحواف تلقائياً'),value:edges,onChanged:crop&&mode!=ScanMode.book?(x)=>update(()=>edges=x):null),
      FilledButton.icon(onPressed:()=>Navigator.pop(c,true),icon:const Icon(Icons.camera_alt_outlined),label:const Text('التقاط الصورة'))
    ])))));
    if(start!=true||!mounted)return;
    setState((){qualityLimit=limit;autoEdges=edges;tab=1;});
    await persistOptions();if(mounted)await camera(crop:crop,mode:mode);
  }
'''+s[end:]
s=replace(s,"Future<void> addSource(Uint8List input,{required bool crop})","Future<void> addSource(Uint8List input,{required bool crop,ScanMode mode=ScanMode.original})")
s=replace(s,"await storePiece(bytes,bytes,const EditSpec());return;","final spec=scanModeEdit(mode);final result=isIdentityEdit(spec)?bytes:await compute(processImage,ProcessRequest(bytes,spec));await storePiece(bytes,result,spec);return;")
s=replace(s,"var initial=const EditSpec();final previous","var initial=scanModeEdit(mode);final previous")
s=replace(s,"multiple:true,autoDetect:autoEdges&&previous.isEmpty","multiple:mode!=ScanMode.book,autoDetect:autoEdges&&previous.isEmpty&&mode!=ScanMode.book")
s=replace(s,"if(!r.another)return;previous.add(r.spec.quad);","if(mode==ScanMode.book){if(previous.isNotEmpty)return;previous.add(r.spec.quad);initial=scanModeEdit(mode,second:true);continue;}if(!r.another)return;previous.add(r.spec.quad);")
s=replace(s,"initial=EditSpec(quad:validQuad(q)?q:fullQuad);","initial=scanModeEdit(mode).copy(quad:validQuad(q)?q:fullQuad);")
old=[l for l in s.splitlines() if l.startswith('  Future<void> camera(')]
assert len(old)==1
s=replace(s,old[0],'''  Future<void> camera({bool crop=true,ScanMode mode=ScanMode.original})async{
    var count=0;
    while(mounted){
      final file=await ImagePicker().pickImage(source:ImageSource.camera,maxWidth:qualityLimit.toDouble(),maxHeight:qualityLimit.toDouble(),imageQuality:qualityLimit==1600?88:95);
      if(file==null)return;
      final before=p.pieces.length;
      try{await addSource(await file.readAsBytes(),crop:crop,mode:mode);}finally{try{await File(file.path).delete();}catch(_){}}
      if(!mounted||p.pieces.length==before)return;
      count++;
      if(mode==ScanMode.idCard&&count==1){if(!await confirm('تصوير الوجه الخلفي للبطاقة؟'))return;}
      else if(mode==ScanMode.batch){if(!await confirm('مسح مستند آخر؟'))return;}
      else{return;}
    }
  }''')
# Mode labels and icons are distinct from their processing presets.
s=replace(s,"double? calibrationScale(double? measured)",'''String scanTitle(ScanMode m)=>switch(m){
  ScanMode.original=>'الأصل',ScanMode.document=>'مستند',ScanMode.idCard=>'بطاقة وهوية',ScanMode.book=>'كتاب مفتوح',ScanMode.whiteboard=>'سبورة',ScanMode.receipt=>'وصل وفاتورة',ScanMode.photo=>'صورة ملونة',ScanMode.mono=>'نص أبيض وأسود',ScanMode.batch=>'مسح متتابع',ScanMode.hd=>'مسح عالي الدقة'
};
IconData scanIcon(ScanMode m)=>switch(m){
  ScanMode.original=>Icons.image_outlined,ScanMode.document=>Icons.description_outlined,ScanMode.idCard=>Icons.badge_outlined,ScanMode.book=>Icons.menu_book,ScanMode.whiteboard=>Icons.dashboard_outlined,ScanMode.receipt=>Icons.receipt_long,ScanMode.photo=>Icons.photo_camera_outlined,ScanMode.mono=>Icons.text_fields,ScanMode.batch=>Icons.collections_outlined,ScanMode.hd=>Icons.hd_outlined
};
String scanHint(ScanMode m)=>switch(m){
  ScanMode.book=>'قص نصف الكتاب الأيمن ثم الأيسر من الالتقاط نفسه؛ يمكن ضبط كل إطار يدوياً. لا يوجد تصحيح انحناء الكتاب بعد.',
  ScanMode.idCard=>'معالجة ملونة لطيفة، مع إمكانية تصوير الوجه الخلفي بعد الأمامي.',
  ScanMode.batch=>'التقط واعتمد المستندات تباعاً دون الرجوع للرئيسية.',
  ScanMode.photo=>'ألوان أصلية دون فلتر افتراضي.',
  ScanMode.whiteboard=>'رفع التباين وتخفيف الظلال مع الحفاظ على الألوان.',
  ScanMode.receipt=>'تخفيف الظلال وتحسين وضوح النصوص الباهتة.',
  ScanMode.mono=>'تحويل النص إلى أبيض وأسود مع تخفيف الظلال.',
  ScanMode.hd=>'الالتقاط حتى 4200 بكسل على أطول ضلع؛ يستغرق وقتاً أطول.',
  _=>'تصحيح منظور المستند وتخفيف الظلال.'
};
double? calibrationScale(double? measured)''')
# Keep a long modal test reliable when quality choices are below the fold.
write('lib/main.dart',s)
s=(root/'lib/engine.dart').read_text()
s=replace(s,"bool isIdentityEdit(EditSpec e)=>",'''enum ScanMode {original,document,idCard,book,whiteboard,receipt,photo,mono,batch,hd}
EditSpec scanModeEdit(ScanMode mode,{bool second=false})=>switch(mode){
  ScanMode.original||ScanMode.photo=>const EditSpec(),
  ScanMode.document||ScanMode.batch=>const EditSpec(shadow:true,contrast:1.12),
  ScanMode.idCard=>const EditSpec(contrast:1.05,sharpness:.12),
  ScanMode.book=>EditSpec(quad:second?const [0.0,0.0,.5,0.0,.5,1.0,0.0,1.0]:const [.5,0.0,1.0,0.0,1.0,1.0,.5,1.0],shadow:true,contrast:1.08),
  ScanMode.whiteboard=>const EditSpec(shadow:true,contrast:1.35,brightness:1.10),
  ScanMode.receipt=>const EditSpec(shadow:true,gray:true,contrast:1.3,brightness:1.08),
  ScanMode.mono=>const EditSpec(shadow:true,mono:true,contrast:1.25),
  ScanMode.hd=>const EditSpec(contrast:1.05,sharpness:.18)
};
bool isIdentityEdit(EditSpec e)=>''')
s=replace(s,"final s=decode(request.bytes),m=homography(q);","final s=decode(request.bytes);final whole=validQuad(q)&&List.generate(8,(i)=>q[i]==fullQuad[i]).every((v)=>v);final m=whole?const <double>[]:homography(q);")
s=replace(s,"final width=math.max(dist(0,1),dist(2,3)),height=math.max(dist(0,3),dist(1,2));","final width=whole?s.width.toDouble():math.max(dist(0,1),dist(2,3)),height=whole?s.height.toDouble():math.max(dist(0,3),dist(1,2));")
s=replace(s,"var out=im.Image(width:w,height:h,numChannels:3);\n  for(var y=0;y<h;y++)","var out=whole?(w==s.width&&h==s.height?s:im.copyResize(s,width:w,height:h)):im.Image(width:w,height:h,numChannels:3);\n  if(!whole)for(var y=0;y<h;y++)")
s=replace(s,"  for(var y=0;y<h;y++){for(var x=0;x<w;x++){\n    final a=out.getPixel","  if(e.shadow||e.gray||e.mono||e.contrast!=1||e.brightness!=1)for(var y=0;y<h;y++){for(var x=0;x<w;x++){\n    final a=out.getPixel")
write('lib/engine.dart',s)
s=(root/'lib/model.dart').read_text()
s=replace(s,"final l=layout;\n    return math.max(1,l.isEmpty?0:l.map((a)=>a.page+1).reduce(math.max));","if(!paper.valid||pieces.isEmpty)return 1;\n    if(paper.fullPage)return pieces.length;\n    if(!paper.free)return (pieces.length+paper.capacity-1)~/paper.capacity;\n    return math.max(1,pieces.map((a)=>a.page+1).reduce(math.max));")
write('lib/model.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,"children:[Wrap(spacing:6,children:[FilterChip(label:const Text('ملون')","children:[Card(color:Theme.of(context).colorScheme.primaryContainer,child:SwitchListTile(secondary:const Icon(Icons.wb_sunny_outlined),title:const Text('إزالة الظلال'),subtitle:const Text('تخفيف الظلال وتصحيح إضاءة الورقة'),value:spec.shadow,onChanged:busy?null:(v){setState(()=>spec=spec.copy(shadow:v));if(thumb!=null)render();})),const SizedBox(height:8),Wrap(spacing:6,children:[FilterChip(label:const Text('ملون')")
s=replace(s,",FilterChip(label:const Text('تقليل الظلال'),selected:spec.shadow,onSelected:busy||(showPreview&&!widget.adjustOnly)?null:(v)=>setState(()=>spec=spec.copy(shadow:v)))","")
# Do not put a full-size image through the expensive render on entry; source is available immediately.
s=replace(s,"if(widget.adjustOnly){await render();}else if(widget.autoDetect){await auto();}","if(widget.adjustOnly&&!isIdentityEdit(spec)){await render();}else if(!widget.adjustOnly&&widget.autoDetect){await auto();}")
# Avoid unnecessary repaint of identical frames.
s=replace(s,"bool shouldRepaint(covariant CropPainter old)=>true;","bool shouldRepaint(covariant CropPainter old)=>old.image!=image||old.quad!=quad||old.previous!=previous||old.cursor!=cursor;")
write('lib/editor.dart',s)
s=(root/'pubspec.yaml').read_text();write('pubspec.yaml',replace(s,'version: 1.2.3+7','version: 1.2.4+8'))
s=(root/'test/engine_test.dart').read_text()
s=replace(s,"void main(){",'''void main(){
  test('Scan modes configure actual processing rather than labels',(){
    expect(scanModeEdit(ScanMode.document).shadow,isTrue);
    expect(scanModeEdit(ScanMode.mono).mono,isTrue);
    expect(isIdentityEdit(scanModeEdit(ScanMode.photo)),isTrue);
    expect(scanModeEdit(ScanMode.receipt).gray,isTrue);
    expect(scanModeEdit(ScanMode.whiteboard).contrast,greaterThan(1));
    final right=scanModeEdit(ScanMode.book),left=scanModeEdit(ScanMode.book,second:true);
    expect(validQuad(right.quad),isTrue);expect(validQuad(left.quad),isTrue);
    expect(right.quad[0],.5);expect(left.quad[2],.5);
  });
  test('Full frame filtering keeps original pixel dimensions',(){
    final src=im.Image(width:120,height:80,numChannels:3);
    im.fill(src,color:im.ColorRgb8(150,120,90));
    final out=im.decodeJpg(processImage(ProcessRequest(im.encodeJpg(src),const EditSpec(gray:true))))!;
    expect(out.width,120);expect(out.height,80);
    final pixel=out.getPixel(20,20);expect((pixel.r-pixel.g).abs(),lessThan(3));
  });''')
write('test/engine_test.dart',s)
s=(root/'test/studio_flow_test.dart').read_text()
s=replace(s,"expect(find.text('خيارات المسح السريع'),findsOneWidget);expect(find.text('دقة عالية'),findsOneWidget);","expect(find.text('خيارات المسح السريع'),findsOneWidget);expect(find.text('كتاب مفتوح'),findsOneWidget);await tester.scrollUntilVisible(find.text('دقة عالية'),220,scrollable:find.byType(Scrollable).last);expect(find.text('دقة عالية'),findsOneWidget);")
s=s.replace("await tester.tapAt(const Offset(12,70));","await tester.tapAt(const Offset(12,40));")
s=replace(s,"void main(){",'''void main(){
  testWidgets('Home does not display the active paper or private project name',(tester)async{
    await tester.binding.setSurfaceSize(const Size(390,844));addTearDown(()=>tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(app(MemoryVault(),Brightness.light));await tester.pumpAndSettle();
    expect(find.text('مشروع اختبار'),findsNothing);
    expect(find.text('مسح المستمسكات وتجهيز الطباعة'),findsOneWidget);
    expect(find.byType(Image),findsNothing);
    expect(tester.takeException(),isNull);
  });''')
write('test/studio_flow_test.dart',s)

# The main screen intentionally displays a progress indicator while a scan modal is open.
# Pump only route animations before dismissal; do not wait for the indefinite spinner.
s=(root/'test/studio_flow_test.dart').read_text()
s=replace(s,"await tester.tap(find.text('المسح السريع'));await tester.pumpAndSettle();","await tester.tap(find.text('المسح السريع'));await tester.pump();await tester.pump(const Duration(milliseconds:500));")
s=replace(s,"await tester.tap(find.text('دقة عالية'));await tester.pumpAndSettle();","await tester.tap(find.text('دقة عالية'));await tester.pump();await tester.pump(const Duration(milliseconds:300));")
s=replace(s,"await tester.ensureVisible(find.text('القوالب'));await tester.tap(find.text('القوالب'));","await tester.scrollUntilVisible(find.text('القوالب'),200);await tester.tap(find.text('القوالب'));")
# Scroll to the dimensions if the grid is below the viewport.
s=replace(s,"expect(find.text('85.6 × 54.0 ملم'),findsWidgets);","await tester.scrollUntilVisible(find.text('85.6 × 54.0 ملم').first,150,scrollable:find.byType(Scrollable).first);expect(find.text('85.6 × 54.0 ملم'),findsWidgets);")
write('test/studio_flow_test.dart',s)

s=(root/'lib/main.dart').read_text()
s=replace(s,"Future<void> edit(Piece a,{double? rotate,bool adjust=false})","Future<void> edit(Piece a,{double? rotate,bool adjust=false,bool removeShadow=false})")
s=replace(s,"EditSpec spec=a.edit;Uint8List out;","EditSpec spec=removeShadow?a.edit.copy(shadow:true):a.edit;Uint8List out;")
s=replace(s,"action('إزالة الظلال',Icons.wb_sunny_outlined,()=>run(()=>edit(a,adjust:true)))","action('إزالة الظلال',Icons.wb_sunny_outlined,()=>run(()=>edit(a,adjust:true,removeShadow:true)))")
write('lib/main.dart',s)

# Live adjustment previews: a serial latest-value queue, independent from full-resolution save.
s=(root/'lib/editor.dart').read_text()
s=replace(s,"import 'dart:math' as math;","import 'dart:async';\nimport 'dart:math' as math;\nimport 'live_preview.dart';")
s=replace(s,"int viewTurns=0;","int viewTurns=0;\n  bool previewWorking=false;String? previewError;\n  late final LivePreviewQueue<EditSpec,Uint8List> live=LivePreviewQueue<EditSpec,Uint8List>(\n    process:(value)=>compute(processImage,ProcessRequest(thumb!,value)),\n    onResult:(data){if(mounted&&!busy)setState(()=>preview=data);},\n    onError:(e){if(mounted&&!busy)setState(()=>previewError='تعذر تحديث المعاينة: $e');},\n    onActivity:(working){if(mounted&&!busy)setState(()=>previewWorking=working);},\n  );\n  void changeSpec(VoidCallback change){setState((){change();previewError=null;if(widget.adjustOnly)showPreview=true;});if(widget.adjustOnly&&thumb!=null)live.submit(spec);}\n")
s=replace(s,"if(widget.adjustOnly&&!isIdentityEdit(spec)){await render();}else if(!widget.adjustOnly&&widget.autoDetect){await auto();}","if(widget.adjustOnly){setState((){preview=t;showPreview=true;});if(!isIdentityEdit(spec))live.submit(spec);}else if(widget.autoDetect){await auto();}")
s=replace(s,"@override void dispose(){image?.dispose();super.dispose();}","@override void dispose(){live.close();image?.dispose();super.dispose();}")
# Save is independent; prevent stale preview tasks from racing the full-resolution render.
a=s.index("  Future<void> render(");b=s.index("  List<Offset> points",a)
s=s[:a]+'''  Future<void> render({bool finish=false,bool another=false})async{
    if(busy||thumb==null)return;
    if(!validQuad(spec.quad)){setState(()=>error='إطار القص غير صالح');return;}
    if(widget.adjustOnly&&!finish){live.submit(spec);return;}
    final chosen=spec;
    setState((){busy=true;error=null;previewError=null;});
    try{
      if(widget.adjustOnly)await live.cancelPendingAndDrain();
      if(!mounted)return;
      if(finish&&widget.normalizeLimit!=null){normalized??=await compute(normalizeWithQuality,NormalizeRequest(widget.source,widget.normalizeLimit!));}
      if(!mounted)return;
      final data=finish&&normalized!=null&&isIdentityEdit(chosen)?normalized!:await compute(processImage,ProcessRequest(finish?(normalized??widget.source):thumb!,chosen));
      if(!mounted)return;
      if(finish){Navigator.pop(context,CropResult(chosen,data,another,normalizedSource:normalized));}
      else{setState((){preview=data;showPreview=true;});}
    }catch(e){if(mounted)setState(()=>error='$e');}
    finally{if(mounted)setState((){busy=false;previewWorking=false;});}
  }
'''+s[b:]
s=replace(s,"(v)=>setState(()=>change(v))","(v)=>changeSpec(()=>change(v))")
s=replace(s,"()=>setState((){spec=const EditSpec();showPreview=false;})","()=>changeSpec((){spec=widget.adjustOnly?EditSpec(quad:List.of(widget.initial.quad)):const EditSpec();showPreview=false;})")
s=replace(s,"onChanged:busy?null:(v){setState(()=>spec=spec.copy(shadow:v));if(thumb!=null)render();}","onChanged:busy?null:(v)=>changeSpec(()=>spec=spec.copy(shadow:v))")
for old in ["(_)=>setState(()=>spec=spec.copy(gray:false,mono:false))","(v)=>setState(()=>spec=spec.copy(gray:v,mono:false))","(v)=>setState(()=>spec=spec.copy(mono:v,gray:false))","()=>setState(()=>spec=spec.copy(angle:(spec.angle+90)%360))","()=>setState(()=>spec=spec.copy(angle:(spec.angle-90)%360))"]:
    s=replace(s,old,old.replace("setState(","changeSpec("))
s=replace(s,"OutlinedButton.icon(onPressed:busy||thumb==null?null:()=>widget.adjustOnly?render():showPreview?setState(()=>showPreview=false):render(),icon:Icon(widget.adjustOnly?Icons.refresh:showPreview?Icons.crop:Icons.visibility),label:Text(widget.adjustOnly?'تحديث المعاينة':showPreview?'تحرير':'معاينة'))","if(!widget.adjustOnly)OutlinedButton.icon(onPressed:busy||thumb==null?null:()=>showPreview?setState(()=>showPreview=false):render(),icon:Icon(showPreview?Icons.crop:Icons.visibility),label:Text(showPreview?'تحرير':'معاينة'))")
s=replace(s,"if(busy)const LinearProgressIndicator(),if(error!=null)","SizedBox(height:3,child:busy||previewWorking?const LinearProgressIndicator():null),if(previewError!=null&&!busy)Padding(padding:const EdgeInsets.symmetric(horizontal:12),child:Text(previewError!,maxLines:2,overflow:TextOverflow.ellipsis,style:TextStyle(color:Theme.of(context).colorScheme.error))),if(error!=null)")
s=replace(s,"Image.memory(preview!,fit:BoxFit.contain)","Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true)")
s=replace(s,"Padding(padding:const EdgeInsets.symmetric(horizontal:8),child:Wrap(spacing:6,children:[","Padding(padding:const EdgeInsets.symmetric(horizontal:8),child:Wrap(spacing:6,runSpacing:4,crossAxisAlignment:WrapCrossAlignment.center,children:[if(widget.adjustOnly)Chip(avatar:Icon(previewWorking?Icons.sync:Icons.visibility_outlined,size:18),label:Text(previewWorking?'تحديث مباشر…':'معاينة مباشرة'))," )
write('lib/editor.dart',s)
write('lib/live_preview.dart','''import 'dart:async';

/// Coalesces rapid changes and limits preview work to one task at a time.
/// Intermediate results can be shown while dragging; the newest input is always
/// processed last. Closing or draining invalidates late results.
class LivePreviewQueue<I,O> {
  LivePreviewQueue({required this.process,required this.onResult,required this.onError,
    required this.onActivity,this.interval=const Duration(milliseconds:100)});
  final Future<O> Function(I) process;
  final void Function(O) onResult;
  final void Function(Object) onError;
  final void Function(bool) onActivity;
  final Duration interval;
  Timer? _timer;
  Future<void>? _running;
  I? _next;
  bool _hasNext=false,_closed=false,_active=false;
  int _epoch=0;
  void _activity(bool value){if(_active==value)return;_active=value;if(!_closed)onActivity(value);}
  void submit(I value){
    if(_closed)return;
    _next=value;_hasNext=true;_activity(true);_schedule();
  }
  void _schedule(){
    if(_closed||!_hasNext||_timer!=null||_running!=null)return;
    _timer=Timer(interval,(){
      _timer=null;
      if(_closed||!_hasNext)return;
      final input=_next as I,epoch=_epoch;
      _next=null;_hasNext=false;
      _running=_execute(input,epoch);
    });
  }
  Future<void> _execute(I value,int epoch)async{
    try{
      // Ensure assignment of _running precedes even a synchronous process error.
      final result=await Future<O>.sync(()=>process(value));
      if(!_closed&&epoch==_epoch)onResult(result);
    }catch(e){if(!_closed&&epoch==_epoch)onError(e);}
    finally{
      _running=null;
      if(!_closed){if(_hasNext){_schedule();}else{_activity(false);}}
    }
  }
  Future<void> cancelPendingAndDrain()async{
    _epoch++;_timer?.cancel();_timer=null;_next=null;_hasNext=false;
    final running=_running;if(running!=null)await running;
    _activity(false);
  }
  void close(){_closed=true;_epoch++;_timer?.cancel();_timer=null;_next=null;_hasNext=false;}
}
''')
write('test/live_preview_test.dart','''import 'dart:async';
import 'package:flutter_test/flutter_test.dart';
import 'package:taba/live_preview.dart';

Future<void> tick()=>Future<void>.delayed(Duration.zero);
void main(){
  test('Live preview coalesces input and serializes processing',()async{
    final calls=<int>[],results=<int>[],states=<bool>[],errors=<Object>[];
    final gates=<Completer<int>>[];
    final q=LivePreviewQueue<int,int>(interval:Duration.zero,process:(v){calls.add(v);final c=Completer<int>();gates.add(c);return c.future;},
      onResult:results.add,onActivity:states.add,onError:errors.add);
    addTearDown(q.close);
    q.submit(1);q.submit(2);await tick();expect(calls,[2]);
    q.submit(3);q.submit(4);await tick();expect(calls,[2]);
    gates.first.complete(20);await tick();await tick();expect(calls,[2,4]);expect(results,[20]);
    gates.last.complete(40);await tick();expect(results,[20,40]);expect(states,[true,false]);expect(errors,isEmpty);
  });
  test('Saving drains preview and suppresses obsolete results',()async{
    final results=<int>[],calls=<int>[];final gate=Completer<int>();
    final q=LivePreviewQueue<int,int>(interval:Duration.zero,process:(v){calls.add(v);return gate.future;},onResult:results.add,onActivity:(_){},onError:(e)=>fail('$e'));
    addTearDown(q.close);
    q.submit(1);await tick();q.submit(2);
    final drained=q.cancelPendingAndDrain();gate.complete(10);await drained;await tick();
    expect(results,isEmpty);expect(calls,[1]);
  });
  test('Closing prevents late callbacks',()async{
    final results=<int>[];final gate=Completer<int>();
    final q=LivePreviewQueue<int,int>(interval:Duration.zero,process:(_)=>gate.future,onResult:results.add,onActivity:(_){},onError:(e)=>fail('$e'));
    q.submit(1);await tick();q.close();gate.complete(10);await tick();expect(results,isEmpty);
  });
}
''')


# Studio 2 development: additional distinct scan presets; preserve existing theme.
s=(root/'lib/engine.dart').read_text()
s=replace(s,'enum ScanMode {original,document,idCard,book,whiteboard,receipt,photo,mono,batch,hd}','enum ScanMode {original,document,idCard,book,whiteboard,receipt,photo,mono,batch,hd,notebook,oldDocument}')
s=replace(s,'ScanMode.hd=>const EditSpec(contrast:1.05,sharpness:.18)','ScanMode.hd=>const EditSpec(contrast:1.05,sharpness:.18),\n  ScanMode.notebook=>const EditSpec(shadow:true,contrast:1.16,sharpness:.10),\n  ScanMode.oldDocument=>const EditSpec(shadow:true,gray:true,contrast:1.18,brightness:1.06,sharpness:.08)')
write('lib/engine.dart',s)
s=(root/'lib/main.dart').read_text()
s=replace(s,"ScanMode.hd=>'مسح عالي الدقة'","ScanMode.hd=>'مسح عالي الدقة',ScanMode.notebook=>'دفتر مدرسي',ScanMode.oldDocument=>'وثيقة قديمة'")
s=replace(s,'ScanMode.hd=>Icons.hd_outlined','ScanMode.hd=>Icons.hd_outlined,ScanMode.notebook=>Icons.menu_book,ScanMode.oldDocument=>Icons.description_outlined')
s=replace(s,"  _=>'تصحيح منظور المستند وتخفيف الظلال.'","  ScanMode.notebook=>'تحسين وضوح خطوط الدفتر مع إزالة الظلال.',\n  ScanMode.oldDocument=>'تحسين الوثائق القديمة الباهتة بالأبيض والرمادي.',\n  _=>'تصحيح منظور المستند وتخفيف الظلال.'")
write('lib/main.dart',s)


# Studio 2: backwards compatible non-destructive tone and manual curvature controls.
s=(root/'lib/model.dart').read_text()
s=replace(s,'final double brightness, contrast, angle, sharpness, denoise;','final double brightness, contrast, angle, sharpness, denoise;\n  final double exposure, saturation, warmth, highlights, shadows, gamma, curvature;')
s=replace(s,'this.denoise=0,this.gray=false','this.denoise=0,this.exposure=0,this.saturation=1,this.warmth=0,this.highlights=0,this.shadows=0,this.gamma=1,this.curvature=0,this.gray=false')
s=replace(s,'double? denoise,bool? gray','double? denoise,double? exposure,double? saturation,double? warmth,double? highlights,double? shadows,double? gamma,double? curvature,bool? gray')
s=replace(s,'denoise:denoise??this.denoise,gray:','denoise:denoise??this.denoise,exposure:exposure??this.exposure,saturation:saturation??this.saturation,warmth:warmth??this.warmth,highlights:highlights??this.highlights,shadows:shadows??this.shadows,gamma:gamma??this.gamma,curvature:curvature??this.curvature,gray:')
s=replace(s,"'denoise':denoise,'gray':gray","'denoise':denoise,'exposure':exposure,'saturation':saturation,'warmth':warmth,'highlights':highlights,'shadows':shadows,'gamma':gamma,'curvature':curvature,'gray':gray")
s=replace(s,"denoise:(j['denoise'] as num).toDouble(),gray:","denoise:(j['denoise'] as num).toDouble(),exposure:_setting(j,'exposure',0,-2,2),saturation:_setting(j,'saturation',1,0,2),warmth:_setting(j,'warmth',0,-1,1),highlights:_setting(j,'highlights',0,-1,1),shadows:_setting(j,'shadows',0,-1,1),gamma:_setting(j,'gamma',1,.5,2),curvature:_setting(j,'curvature',0,-1,1),gray:")
s=replace(s,'class EditSpec {', '''double _setting(Map<String,dynamic> j,String key,double fallback,double lo,double hi){
  final v=j[key];return v is num&&v.isFinite?v.clamp(lo,hi).toDouble():fallback;
}
class EditSpec {''')
s=replace(s,'  Map<String,dynamic> toJson()=>{\'quad\':quad','  bool get advancedIdentity=>exposure==0&&saturation==1&&warmth==0&&highlights==0&&shadows==0&&gamma==1&&curvature==0;\n  Map<String,dynamic> toJson()=>{\'quad\':quad')
write('lib/model.dart',s)
s=(root/'lib/engine.dart').read_text()
s=replace(s,'&& !e.shadow;','&& !e.shadow && e.advancedIdentity;')
s=replace(s,'  // Low-resolution background estimation, followed by local normalization.','  if(!e.advancedIdentity)out=applyAdvancedImage(out,e);\n  // Low-resolution background estimation, followed by local normalization.')
s+='''
// Inverse smooth warp; preserves all four edges and uses bilinear sampling.
// Manual correction is deliberately adjustable rather than guessing book shape.
im.Image applyAdvancedImage(im.Image src,EditSpec e){
  final w=src.width,h=src.height;
  final c=e.curvature.clamp(-1.0,1.0).toDouble();
  final gain=math.pow(2,e.exposure.clamp(-2.0,2.0)).toDouble();
  final sat=e.saturation.clamp(0.0,2.0).toDouble();
  final warmth=e.warmth.clamp(-1.0,1.0).toDouble()*32;
  final gamma=e.gamma.clamp(.5,2.0).toDouble();
  final tone=List<double>.generate(256,(i){
    final t=i/255;
    final v=(t*gain+e.shadows.clamp(-1.0,1.0)*.35*(1-t)*(1-t)+e.highlights.clamp(-1.0,1.0)*.35*t*t).clamp(0.0,1.0);
    return 255*math.pow(v,1/gamma).toDouble();
  });
  final out=im.Image(width:w,height:h,numChannels:3);
  for(var y=0;y<h;y++){
    final v=y/(h-1);
    for(var x=0;x<w;x++){
      final u=x/(w-1);
      final sy=((v+c*.48*math.sin(math.pi*u)*v*(1-v))*(h-1)).clamp(0.0,(h-1).toDouble()).toDouble();
      final y0=sy.floor(),y1=math.min(h-1,y0+1),f=sy-y0;
      final a=src.getPixel(x,y0),b=src.getPixel(x,y1);
      double sample(num a,num b)=>tone[(a*(1-f)+b*f).round().clamp(0,255).toInt()];
      final r=sample(a.r,b.r),g=sample(a.g,b.g),bl=sample(a.b,b.b);
      final lum=.2126*r+.7152*g+.0722*bl;
      out.setPixelRgb(x,y,(lum+(r-lum)*sat+warmth).clamp(0,255),(lum+(g-lum)*sat).clamp(0,255),(lum+(bl-lum)*sat-warmth).clamp(0,255));
    }
  }
  return out;
}
'''
write('lib/engine.dart',s)
s=(root/'lib/main.dart').read_text()
s=replace(s,'لا يوجد تصحيح انحناء الكتاب بعد.','يمكن تصحيح الانحناء يدوياً من أدوات المعالجة.')
write('lib/main.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,'  void changeSpec(VoidCallback change){setState((){change();previewError=null;if(widget.adjustOnly)showPreview=true;});if(widget.adjustOnly&&thumb!=null)live.submit(spec);}', '''  final undoStack=<EditSpec>[],redoStack=<EditSpec>[];
  bool compareOriginal=false;
  void changeSpec(VoidCallback change){
    setState((){
      undoStack.add(spec);if(undoStack.length>60)undoStack.removeAt(0);
      redoStack.clear();change();compareOriginal=false;previewError=null;
      if(widget.adjustOnly)showPreview=true;
    });
    if(widget.adjustOnly&&thumb!=null)live.submit(spec);
  }
  void travelHistory(bool undo){
    final from=undo?undoStack:redoStack,to=undo?redoStack:undoStack;
    if(from.isEmpty||busy)return;
    setState((){to.add(spec);spec=from.removeLast();compareOriginal=false;previewError=null;if(widget.adjustOnly)showPreview=true;});
    if(widget.adjustOnly&&thumb!=null)live.submit(spec);
  }''')
s=replace(s,'showPreview&&preview!=null?Center(child:Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true))','widget.adjustOnly&&compareOriginal&&thumb!=null?Center(child:Image.memory(thumb!,fit:BoxFit.contain,gaplessPlayback:true)):showPreview&&preview!=null?Center(child:Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true))')
s=replace(s,"slider('إزالة التشويش',spec.denoise,0,1,(v)=>spec=spec.copy(denoise:v))",'''slider('إزالة التشويش',spec.denoise,0,1,(v)=>spec=spec.copy(denoise:v)),
    Card(child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Text('الإضاءة والألوان',style:Theme.of(context).textTheme.titleMedium),
      slider('التعريض',spec.exposure,-2,2,(v)=>spec=spec.copy(exposure:v)),
      slider('المناطق المضيئة',spec.highlights,-1,1,(v)=>spec=spec.copy(highlights:v)),
      slider('المناطق الداكنة',spec.shadows,-1,1,(v)=>spec=spec.copy(shadows:v)),
      slider('غاما',spec.gamma,.5,2,(v)=>spec=spec.copy(gamma:v)),
      slider('تشبع الألوان',spec.saturation,0,2,(v)=>spec=spec.copy(saturation:v)),
      slider('حرارة الألوان',spec.warmth,-1,1,(v)=>spec=spec.copy(warmth:v))
    ]))),
    Card(child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Text('تصحيح انحناء الصفحة',style:Theme.of(context).textTheme.titleMedium),
      const Text('ضبط يدوي لتقويم انحناء سطور الكتاب، بعد ضبط إطار القص.'),
      slider('الانحناء',spec.curvature,-1,1,(v)=>spec=spec.copy(curvature:v))
    ])))''')
s=replace(s,"if(widget.adjustOnly)Chip(avatar:Icon(previewWorking?",'''if(widget.adjustOnly)...[
    IconButton(tooltip:'تراجع',onPressed:busy||undoStack.isEmpty?null:()=>travelHistory(true),icon:const Icon(Icons.undo)),
    IconButton(tooltip:'إعادة',onPressed:busy||redoStack.isEmpty?null:()=>travelHistory(false),icon:const Icon(Icons.redo)),
    FilterChip(label:Text(compareOriginal?'الأصل':'قبل / بعد'),selected:compareOriginal,onSelected:busy?null:(v)=>setState(()=>compareOriginal=v)),
    ],if(widget.adjustOnly)Chip(avatar:Icon(previewWorking?''')
write('lib/editor.dart',s)
write('test/studio_advanced_test.dart','''import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as im;
import 'package:taba/model.dart';
import 'package:taba/engine.dart';

void main(){
  test('Advanced controls default to identity and persist without breaking old projects',(){
    final old=const EditSpec().toJson()..remove('curvature')..remove('exposure')..remove('saturation')..remove('warmth')..remove('highlights')..remove('shadows')..remove('gamma');
    expect(EditSpec.fromJson(old).advancedIdentity,isTrue);
    final edit=const EditSpec(exposure:1,saturation:.4,warmth:.2,highlights:.3,shadows:.2,gamma:1.3,curvature:.5);
    final restored=EditSpec.fromJson(edit.toJson());
    expect(restored.toJson(),edit.toJson());
    expect(isIdentityEdit(restored),isFalse);
  });
  test('Tone controls affect real output pixels',(){
    final src=im.Image(width:16,height:16,numChannels:3);
    im.fill(src,color:im.ColorRgb8(64,64,64));
    final out=applyAdvancedImage(src,const EditSpec(exposure:1));
    expect(out.getPixel(5,5).r,greaterThan(100));
    expect(out.width,16);expect(out.height,16);
  });
  test('Manual curvature warps interior without moving edges',(){
    final src=im.Image(width:21,height:21,numChannels:3);
    for(var y=0;y<21;y++){for(var x=0;x<21;x++){src.setPixelRgb(x,y,y*10,y*10,y*10);}}
    final out=applyAdvancedImage(src,const EditSpec(curvature:1));
    expect(out.getPixel(10,10).r,greaterThan(src.getPixel(10,10).r));
    expect(out.getPixel(10,0).r,src.getPixel(10,0).r);
    expect(out.getPixel(0,10).r,src.getPixel(0,10).r);
  });
}
''')


# Studio 2: layer metadata, transparent editable overlays, and atomic batch processing.
s=(root/'lib/model.dart').read_text()
s=replace(s,'  final bool fit;\n  const Piece','  final bool fit,locked,hidden;\n  final String kind,label;\n  final int argb;\n  const Piece')
s=replace(s,'this.page=0,this.fit=true});','this.page=0,this.fit=true,this.locked=false,this.hidden=false,this.kind=\'image\',this.label=\'\',this.argb=0xff222222});')
s=replace(s,'Piece copy({String? id,String? result,EditSpec? edit,double? x,double? y,double? w,double? h,int? page,bool? fit})=>Piece(id:id??this.id,source:source,result:result??this.result,edit:edit??this.edit,x:x??this.x,y:y??this.y,w:w??this.w,h:h??this.h,page:page??this.page,fit:fit??this.fit);','Piece copy({String? id,String? source,String? result,EditSpec? edit,double? x,double? y,double? w,double? h,int? page,bool? fit,bool? locked,bool? hidden,String? kind,String? label,int? argb})=>Piece(id:id??this.id,source:source??this.source,result:result??this.result,edit:edit??this.edit,x:x??this.x,y:y??this.y,w:w??this.w,h:h??this.h,page:page??this.page,fit:fit??this.fit,locked:locked??this.locked,hidden:hidden??this.hidden,kind:kind??this.kind,label:label??this.label,argb:argb??this.argb);')
s=replace(s,"'page':page,'fit':fit};","'page':page,'fit':fit,'locked':locked,'hidden':hidden,'kind':kind,'label':label,'argb':argb};")
s=replace(s,"page:j['page'] as int,fit:j['fit'] as bool);","page:j['page'] as int,fit:j['fit'] as bool,locked:j['locked'] as bool? ?? false,hidden:j['hidden'] as bool? ?? false,kind:j['kind'] as String? ?? 'image',label:j['label'] as String? ?? '',argb:j['argb'] as int? ?? 0xff222222);")
s=replace(s,'  bool get fits => paper.valid && pageCount<=500 && layout.every','  bool get fits => paper.valid && pageCount<=500 && pieces.every((a)=>const [\'image\',\'text\',\'rectangle\',\'ellipse\',\'line\',\'stamp\'].contains(a.kind)&&a.label.length<=500&&a.argb>=0&&a.argb<=0xffffffff) && layout.every')
s=replace(s,'  bool get advancedIdentity=>','''  EditSpec toneFrom(EditSpec other)=>copy(brightness:other.brightness,contrast:other.contrast,sharpness:other.sharpness,denoise:other.denoise,gray:other.gray,mono:other.mono,shadow:other.shadow,exposure:other.exposure,saturation:other.saturation,warmth:other.warmth,highlights:other.highlights,shadows:other.shadows,gamma:other.gamma);
  bool get advancedIdentity=>''')
write('lib/model.dart',s)
s=(root/'lib/backup.dart').read_text()
s=replace(s,'Piece(id:newId(),source:map[a.source]!,result:map[a.result]!,edit:a.edit,x:a.x,y:a.y,w:a.w,h:a.h,page:a.page,fit:a.fit)','a.copy(id:newId(),source:map[a.source]!,result:map[a.result]!)')
write('lib/backup.dart',s)
s=(root/'lib/export.dart').read_text()
s=replace(s,'for(final a in project.layout){','for(final a in project.layout.where((a)=>!a.piece.hidden)){')
s=replace(s,'final placements=project.layout;','final placements=project.layout.where((a)=>!a.piece.hidden).toList();')
s=replace(s,'final image=images[key]??pw.MemoryImage(await compute(preparePrint,PrintRequest(await vault.image(a.piece.result),a.w,a.h,a.piece.fit)));','final image=images[key]??pw.MemoryImage(a.piece.kind==\'image\'?await compute(preparePrint,PrintRequest(await vault.image(a.piece.result),a.w,a.h,a.piece.fit)):await vault.image(a.piece.result));')
s=replace(s,'child:pw.Image(image,fit:pw.BoxFit.fill)','child:pw.Image(image,fit:a.piece.kind==\'image\'?pw.BoxFit.fill:pw.BoxFit.contain)')
s=replace(s,'if(p.guides){','if(p.guides&&a.piece.kind==\'image\'){')
write('lib/export.dart',s)
write('lib/overlays.dart','''import 'dart:ui' as ui;
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';

const overlayKinds={'text':'نص','rectangle':'مستطيل','ellipse':'دائرة / بيضاوي','line':'خط','stamp':'ختم نصي'};
String layerName(String kind,String label)=>kind=='image'?'مستمسك':(label.isEmpty?overlayKinds[kind]??kind:label);

class OverlayValue {
  final String kind,label;
  final int argb;
  const OverlayValue(this.kind,this.label,this.argb);
}
Future<OverlayValue?> chooseOverlay(BuildContext context,{OverlayValue? initial})async{
  var kind=initial?.kind??'text',argb=initial?.argb??0xff222222;
  final controller=TextEditingController(text:initial?.label??'');
  final result=await showDialog<OverlayValue>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update){
    final hasText=kind=='text'||kind=='stamp';
    return AlertDialog(title:Text(initial==null?'إضافة طبقة':'تحرير الطبقة'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
      DropdownButtonFormField<String>(initialValue:kind,decoration:const InputDecoration(labelText:'نوع الطبقة'),items:overlayKinds.entries.map((e)=>DropdownMenuItem(value:e.key,child:Text(e.value))).toList(),onChanged:initial!=null?null:(v)=>update(()=>kind=v!)),
      if(hasText)TextField(controller:controller,maxLength:300,maxLines:3,onChanged:(_)=>update((){}),decoration:const InputDecoration(labelText:'النص')),
      const SizedBox(height:12),const Text('لون الطبقة'),
      Wrap(spacing:8,runSpacing:8,children:[for(final c in const [0xff222222,0xff195d49,0xff244e99,0xffba3333,0xff896b36,0xff7c49a4])
        ChoiceChip(label:Icon(argb==c?Icons.check:Icons.circle,color:Color(c)),selected:argb==c,onSelected:(_)=>update(()=>argb=c))])
    ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:hasText&&controller.text.trim().isEmpty?null:()=>Navigator.pop(ctx,OverlayValue(kind,hasText?controller.text.trim():'',argb)),child:const Text('اعتماد'))]);
  }));
  controller.dispose();return result;
}
Future<Uint8List> renderOverlay(OverlayValue value)async{
  const width=1200;
  final height=value.kind=='line'?150:value.kind=='text'?420:720;
  final recorder=ui.PictureRecorder(),canvas=Canvas(recorder);
  final color=Color(value.argb);
  final pen=Paint()..color=color..strokeWidth=14..style=PaintingStyle.stroke;
  final rect=Rect.fromLTWH(28,28,width-56,height-56);
  switch(value.kind){
    case 'rectangle':canvas.drawRect(rect,pen);break;
    case 'ellipse':canvas.drawOval(rect,pen);break;
    case 'line':canvas.drawLine(Offset(20,height/2),Offset(width-20,height/2),pen);break;
    case 'stamp':canvas.drawOval(rect,pen);break;
  }
  if(value.kind=='text'||value.kind=='stamp'){
    var size=value.kind=='stamp'?100.0:120.0;
    final maxWidth=value.kind=='stamp'?width*.72:width-80.0,maxHeight=height*.68;
    final painter=TextPainter(textDirection:TextDirection.rtl,textAlign:TextAlign.center);
    while(true){
      painter.text=TextSpan(text:value.label,style:TextStyle(color:color,fontSize:size,fontWeight:value.kind=='stamp'?FontWeight.bold:FontWeight.w500));
      painter.layout(maxWidth:maxWidth);
      if(painter.height<=maxHeight||size<=16)break;
      size*=.82;
    }
    painter.paint(canvas,Offset((width-painter.width)/2,(height-painter.height)/2));
    painter.dispose();
  }
  final picture=recorder.endRecording();
  try{
    final image=await picture.toImage(width,height);
    try{final data=await image.toByteData(format:ui.ImageByteFormat.png);if(data==null)throw StateError('تعذر رسم الطبقة');return data.buffer.asUint8List(data.offsetInBytes,data.lengthInBytes);}
    finally{image.dispose();}
  }finally{picture.dispose();}
}
''')
s=(root/'lib/main.dart').read_text()
s=replace(s,"import 'model.dart';","import 'model.dart';\nimport 'overlays.dart';\nimport 'pdf_tools.dart';")
s=replace(s,"  String archiveQuery='';","  String archiveQuery='';\n  bool batchCancel=false;\n  int batchDone=0,batchTotal=0;")
s=replace(s,'async{final bytes=await v.image(a.source);EditSpec spec=removeShadow','async{if(a.locked){toast(\'الطبقة مقفلة\');return;}if(a.kind!=\'image\'){if(rotate==null)await editOverlay(a);else toast(\'اضبط الطبقة من خصائصها\');return;}final bytes=await v.image(a.source);EditSpec spec=removeShadow')
s=line(s,'  Future<void> replace(Piece a)', '''  Future<void> replace(Piece a)async{
    final old=p.pieces.firstWhere((b)=>b.id==a.id);
    if(old.locked&&(a.source!=old.source||a.result!=old.result||a.x!=old.x||a.y!=old.y||a.w!=old.w||a.h!=old.h||a.page!=old.page||a.fit!=old.fit)){toast('افتح قفل الطبقة أولاً');return;}
    await commit(p.copy(pieces:p.pieces.map((b)=>b.id==a.id?a:b).toList()));
  }
  Future<void> deletePiece(Piece a)async{if(a.locked){toast('افتح قفل الطبقة أولاً');return;}await commit(p.copy(pieces:p.pieces.where((b)=>b.id!=a.id).toList()));}
  Future<void> addOverlay()async{
    final value=await chooseOverlay(context);if(value==null||!mounted)return;
    if(!p.paper.free){
      if(!await confirm('تفعيل التوزيع الحر لإضافة الطبقات؟'))return;
      await changePaper(p.paper.copy(free:true,fullPage:false));
    }
    if(!mounted)return;
    final bytes=await renderOverlay(value),id=await v.putImage(bytes);
    try{
      final paper=p.paper,w=math.min(80.0,(paper.w-2*paper.margin)/paper.scaleX),h=math.min(value.kind=='line'?10.0:value.kind=='text'?28.0:48.0,(paper.h-2*paper.margin)/paper.scaleY);
      final a=Piece(id:newId(),source:id,result:id,kind:value.kind,label:value.label,argb:value.argb,x:paper.margin,y:paper.margin,w:w,h:h,page:page);
      await commit(p.copy(pieces:[...p.pieces,a]));if(mounted)setState(()=>selected=a.id);
    }catch(_){try{await v.removeImage(id);}catch(_){}rethrow;}
  }
  Future<void> editOverlay(Piece a)async{
    if(a.locked){toast('افتح قفل الطبقة أولاً');return;}
    final value=await chooseOverlay(context,initial:OverlayValue(a.kind,a.label,a.argb));if(value==null||!mounted)return;
    final id=await v.putImage(await renderOverlay(value));
    try{await replace(a.copy(source:id,result:id,label:value.label,argb:value.argb));}
    catch(_){try{await v.removeImage(id);}catch(_){}rethrow;}
  }
  Future<void> batchEdit()async{
    final images=p.pieces.where((a)=>a.kind=='image'&&!a.locked).toList();
    if(images.isEmpty){toast('لا توجد صور غير مقفلة للمعالجة');return;}
    final chosen=images.map((a)=>a.id).toSet();
    var preset='document',rotation=false;
    final accepted=await showDialog<bool>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update)=>AlertDialog(
      title:const Text('معالجة جماعية'),content:SizedBox(width:400,child:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        DropdownButtonFormField<String>(initialValue:preset,decoration:const InputDecoration(labelText:'إعداد المعالجة'),items:[for(final e in {'document':'مستند نظيف','receipt':'فاتورة باهتة','mono':'أبيض وأسود','whiteboard':'سبورة','photo':'ألوان أصلية',if(item!=null&&item!.kind=='image')'selected':'نسخ إعدادات الصورة المحددة'}.entries)DropdownMenuItem(value:e.key,child:Text(e.value))],onChanged:(v)=>update(()=>preset=v!)),
        SwitchListTile(title:const Text('تدوير ٩٠°'),value:rotation,onChanged:(v)=>update(()=>rotation=v)),
        CheckboxListTile(title:const Text('تحديد الكل'),value:chosen.length==images.length,onChanged:(v)=>update((){chosen.clear();if(v==true)chosen.addAll(images.map((a)=>a.id));})),
        for(final a in images)CheckboxListTile(title:Text('مستمسك ${p.pieces.indexOf(a)+1}'),value:chosen.contains(a.id),onChanged:(v)=>update((){if(v==true){chosen.add(a.id);}else{chosen.remove(a.id);}}))
      ]))),actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('إلغاء')),FilledButton(onPressed:chosen.isEmpty?null:()=>Navigator.pop(ctx,true),child:const Text('تطبيق'))])));
    if(accepted!=true||!mounted)return;
    final tone=preset=='selected'?item!.edit:scanModeEdit(ScanMode.values.firstWhere((m)=>m.name==preset));
    final staged=<String>[],updated=<Piece>[];
    setState((){batchCancel=false;batchDone=0;batchTotal=chosen.length;});
    var committed=false;
    try{
      for(final a in p.pieces){
        if(batchCancel||!mounted)return;
        if(!chosen.contains(a.id)){updated.add(a);continue;}
        var spec=a.edit.toneFrom(tone);
        if(rotation)spec=spec.copy(angle:(spec.angle+90)%360);
        final bytes=await compute(processImage,ProcessRequest(await v.image(a.source),spec));
        if(batchCancel||!mounted)return;
        final id=await v.putImage(bytes);staged.add(id);updated.add(a.copy(result:id,edit:spec));
        if(mounted)setState(()=>batchDone++);
      }
      if(batchCancel||!mounted)return;
      await commit(p.copy(pieces:updated));committed=true;toast('تمت معالجة ${chosen.length} صورة');
    }finally{
      if(!committed){for(final id in staged){try{await v.removeImage(id);}catch(_){}}}
      if(mounted)setState((){batchTotal=0;batchDone=0;batchCancel=false;});
    }
  }''')
# The outer source is a Python string, so remove the JS-protective escape in Dart interpolations.
s=replace(s,'a.copy(id:newId()),page','a.copy(id:newId(),locked:false,hidden:false),page')
s=replace(s,'if(i<0||j<0)return;final a=list[i];','if(i<0||j<0)return;if(list[i].locked||list[j].locked){toast(\'الطبقة مقفلة\');return;}final a=list[i];')
s=replace(s,'Future<void> layer(Piece a,bool front)async{final list','Future<void> layer(Piece a,bool front)async{if(a.locked){toast(\'افتح قفل الطبقة أولاً\');return;}final list')
# Replace the deletion callbacks only, leaving bulk delete explicitly confirmed.
s=replace(s,"action('حذف',Icons.delete_outline,()=>run(()=>commit(p.copy(pieces:p.pieces.where((b)=>b.id!=a.id).toList()))))","action('حذف',Icons.delete_outline,()=>run(()=>deletePiece(a)))")
s=replace(s,"WorkButton('حذف',Icons.delete_outline,work(()=>commit(p.copy(pieces:p.pieces.where((b)=>b.id!=a.id).toList()))),danger:true)","WorkButton('حذف',Icons.delete_outline,work(()=>deletePiece(a)),danger:true)")
s=replace(s,'visibleLayout.where((a)=>a.page==page)','visibleLayout.where((a)=>a.page==page&&!a.piece.hidden)')
s=replace(s,'current.layout.where((a)=>a.page==0)','current.layout.where((a)=>a.page==0&&!a.piece.hidden)')
s=replace(s,"('paste','لصق من الحافظة',Icons.content_paste)","('paste','لصق من الحافظة',Icons.content_paste),('overlay','إضافة نص أو شكل أو ختم',Icons.layers_outlined)")
s=replace(s,"case 'paste':await paste();break;","case 'paste':await paste();break;case 'overlay':await addOverlay();break;")
s=line(s,'  Future<void> layersMenu()', '''  Future<void> layersMenu()async{
    if(p.pieces.isEmpty){await addOverlay();return;}
    final id=await showModalBottomSheet<String>(context:context,showDragHandle:true,isScrollControlled:true,builder:(c)=>SafeArea(child:FractionallySizedBox(heightFactor:.75,child:ListView(children:[
      const Padding(padding:EdgeInsets.all(16),child:Text('الطبقات — اختر المستمسك')),
      ListTile(leading:const Icon(Icons.add),title:const Text('إضافة نص أو شكل أو ختم'),onTap:()=>Navigator.pop(c,'__add__')),
      for(final a in p.pieces.reversed)ListTile(leading:Icon(a.hidden?Icons.visibility_off_outlined:Icons.layers_outlined),title:Text(a.kind=='image'?'مستمسك '+(p.pieces.indexOf(a)+1).toString():layerName(a.kind,a.label)),subtitle:Text(a.locked?'مقفلة':'صفحة '+(p.layout.firstWhere((x)=>x.piece.id==a.id).page+1).toString()),selected:selected==a.id,onTap:()=>Navigator.pop(c,a.id))
    ]))));
    if(id==null||!mounted)return;if(id=='__add__'){await addOverlay();return;}
    setState((){selected=id;page=p.layout.firstWhere((a)=>a.piece.id==id).page;});
    final a=item!;
    final action=await showModalBottomSheet<String>(context:context,showDragHandle:true,builder:(c)=>SafeArea(child:Wrap(children:[
      ListTile(leading:Icon(a.locked?Icons.lock_open:Icons.lock_outline),title:Text(a.locked?'فتح القفل':'قفل الطبقة'),onTap:()=>Navigator.pop(c,'lock')),
      ListTile(leading:Icon(a.hidden?Icons.visibility:Icons.visibility_off),title:Text(a.hidden?'إظهار الطبقة':'إخفاء الطبقة'),onTap:()=>Navigator.pop(c,'visibility')),
      if(!a.locked&&a.kind!='image')ListTile(leading:const Icon(Icons.edit),title:const Text('تحرير النص أو الشكل'),onTap:()=>Navigator.pop(c,'edit')),
      if(!a.locked&&p.paper.free)...[
        ListTile(leading:const Icon(Icons.flip_to_front),title:const Text('إحضار إلى الأمام'),onTap:()=>Navigator.pop(c,'front')),
        ListTile(leading:const Icon(Icons.flip_to_back),title:const Text('إرسال إلى الخلف'),onTap:()=>Navigator.pop(c,'back')),
        ListTile(leading:const Icon(Icons.open_with),title:const Text('الموضع والحجم'),onTap:()=>Navigator.pop(c,'position'))],
      ListTile(leading:const Icon(Icons.copy),title:const Text('تكرار الطبقة'),onTap:()=>Navigator.pop(c,'copy')),
    ])));
    if(action==null||!mounted)return;
    switch(action){case 'lock':await replace(a.copy(locked:!a.locked));break;case 'visibility':await replace(a.copy(hidden:!a.hidden));break;case 'edit':await editOverlay(a);break;case 'front':await layer(a,true);break;case 'back':await layer(a,false);break;case 'position':await placeDialog(a);break;case 'copy':await duplicate(a);break;}
  }''')
s=replace(s,"const Text('معالجة كل مستمسك على حدة',style:TextStyle(fontSize:15)),","const Text('معالجة كل مستمسك على حدة',style:TextStyle(fontSize:15)),\n      const SizedBox(height:10),panel(title:'المعالجة الجماعية',icon:Icons.auto_fix_high,color:const Color(0xff287d89),subtitle:'تطبيق إعدادات موحدة على صور مختارة',onTap:()=>run(batchEdit)),\n      if(batchTotal>0)...[LinearProgressIndicator(value:batchDone/batchTotal),Text(batchDone.toString()+' / '+batchTotal.toString()),OutlinedButton(onPressed:batchCancel?null:()=>setState(()=>batchCancel=true),child:const Text('إلغاء المعالجة'))],")
s=replace(s,"const SizedBox(height:6),Text('مستمسك '+(i+1).toString()","const SizedBox(height:6),Text(a.kind=='image'?'مستمسك '+(i+1).toString():layerName(a.kind,a.label)")
s=replace(s,"const SectionTitle('معاينة الطباعة'),Card(","const SectionTitle('معاينة الطباعة'),panel(title:'أدوات PDF والطباعة المتقدمة',icon:Icons.picture_as_pdf_outlined,color:const Color(0xff287d89),subtitle:'دمج، استخراج، ترتيب، ضغط، كتيب وملصق',onTap:()=>Navigator.push<void>(context,MaterialPageRoute(builder:(_)=>const PdfTools()))),Card(")
write('lib/main.dart',s)
# Keep only one before/after control in the adjustment toolbar.
s=(root/'lib/editor.dart').read_text()
s=replace(s,"if(widget.adjustOnly)OutlinedButton.icon(onPressed:busy||preview==null?null:()=>setState(()=>showPreview=!showPreview),icon:const Icon(Icons.compare),label:Text(showPreview?'عرض الأصل':'عرض النتيجة'))","")
write('lib/editor.dart',s)


write('lib/pdf_tools.dart','''import 'dart:io';
import 'dart:ui' as ui;
import 'package:file_picker/file_picker.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:image/image.dart' as im;
import 'package:pdf/pdf.dart';
import 'package:pdf/widgets.dart' as pw;
import 'package:printing/printing.dart';

class PdfPageEntry {
  final Uint8List bytes;
  final double width,height;
  final int turns;
  final String title;
  const PdfPageEntry(this.bytes,this.width,this.height,this.title,{this.turns=0});
  PdfPageEntry rotate()=>PdfPageEntry(bytes,width,height,title,turns:(turns+1)%4);
}
List<int> bookletOrder(int count){
  if(count<1)return [];
  final n=((count+3)~/4)*4;
  final out=<int>[];
  for(var i=0;i<n~/4;i++){
    out.addAll([n-1-i*2,i*2,i*2+1,n-2-i*2]);
  }
  return out.map((i)=>i<count?i:-1).toList();
}
typedef RasterRequest=({Uint8List bytes,int turns,int quality});
Uint8List rasterJpeg(RasterRequest request){
  final raw=im.decodeImage(request.bytes);if(raw==null)throw const FormatException('صورة غير صالحة');
  var image=im.bakeOrientation(raw);
  if(request.turns!=0)image=im.copyRotate(image,angle:90*request.turns);
  final flat=im.Image(width:image.width,height:image.height,numChannels:3);im.fill(flat,color:im.ColorRgb8(255,255,255));im.compositeImage(flat,image);
  return im.encodeJpg(flat,quality:request.quality);
}
typedef TileRequest=({Uint8List bytes,int tiles,int quality});
List<Uint8List> posterTiles(TileRequest r){
  final src=im.decodeImage(r.bytes);if(src==null)throw const FormatException('صورة غير صالحة');
  if(src.width<r.tiles||src.height<r.tiles)throw const FormatException('الصورة صغيرة');
  final out=<Uint8List>[];
  for(var y=0;y<r.tiles;y++){for(var x=0;x<r.tiles;x++){
    final x0=x*src.width~/r.tiles,x1=(x+1)*src.width~/r.tiles,y0=y*src.height~/r.tiles,y1=(y+1)*src.height~/r.tiles;
    out.add(im.encodeJpg(im.copyCrop(src,x:x0,y:y0,width:x1-x0,height:y1-y0),quality:r.quality));
  }}
  return out;
}
class PdfTools extends StatefulWidget{
  const PdfTools({super.key});
  @override State<PdfTools> createState()=>_PdfToolsState();
}
class _PdfToolsState extends State<PdfTools>{
  final pages=<PdfPageEntry>[];
  final selected=<PdfPageEntry>{};
  final watermark=TextEditingController();
  bool busy=false,numbers=false,booklet=false;
  int dpi=180,quality=85,tiles=1;
  String? error;
  @override void dispose(){watermark.dispose();super.dispose();}
  Future<void> run(Future<void> Function() work)async{
    if(busy)return;setState((){busy=true;error=null;});
    try{await work();}catch(e){if(mounted)setState(()=>error='تعذر إتمام العملية: '+e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
  }
  void addPage(PdfPageEntry p){
    if(pages.length>=100||pages.fold<int>(0,(n,a)=>n+a.bytes.length)+p.bytes.length>64*1024*1024)throw StateError('الحد الأقصى ١٠٠ صفحة أو ٦٤ ميغابايت في الجلسة');
    if(mounted)setState((){pages.add(p);selected.add(p);});
  }
  Future<void> import()async{
    final files=await FilePicker.platform.pickFiles(allowMultiple:true,type:FileType.custom,allowedExtensions:['pdf','jpg','jpeg','png','webp'],withData:false);
    if(files==null)return;
    for(final f in files.files){
      if(!mounted)return;
      if(f.path==null||f.size>45*1024*1024)throw StateError('الملف كبير أو غير قابل للقراءة: '+f.name);
      final bytes=await File(f.path!).readAsBytes();
      if(f.extension?.toLowerCase()=='pdf'){
        var i=0;
        await for(final raster in Printing.raster(bytes,dpi:dpi.toDouble())){
          if(!mounted)return;
          final jpeg=await compute(rasterJpeg,(bytes:await raster.toPng(),turns:0,quality:92));
          addPage(PdfPageEntry(jpeg,raster.width*72/dpi,raster.height*72/dpi,f.name+' · '+(++i).toString()));
        }
      }else{
        final jpeg=await compute(rasterJpeg,(bytes:bytes,turns:0,quality:92));
        addPage(PdfPageEntry(jpeg,PdfPageFormat.a4.width,PdfPageFormat.a4.height,f.name));
      }
    }
  }
  void move(int index,int delta){
    final to=index+delta;if(to<0||to>=pages.length)return;
    setState((){final p=pages.removeAt(index);pages.insert(to,p);});
  }
  void rotate(int index){
    setState((){final old=pages[index],p=old.rotate();pages[index]=p;if(selected.remove(old))selected.add(p);});
  }
  Future<Uint8List?> watermarkBytes()async{
    final text=watermark.text.trim();if(text.isEmpty)return null;
    final recorder=ui.PictureRecorder(),canvas=Canvas(recorder);
    final painter=TextPainter(text:TextSpan(text:text,style:const TextStyle(color:Color(0x55777777),fontSize:64,fontWeight:FontWeight.bold)),textDirection:TextDirection.rtl,textAlign:TextAlign.center);
    painter.layout(maxWidth:950);painter.paint(canvas,Offset((1000-painter.width)/2,(200-painter.height)/2));painter.dispose();
    final picture=recorder.endRecording();
    try{final image=await picture.toImage(1000,200);try{final data=await image.toByteData(format:ui.ImageByteFormat.png);return data?.buffer.asUint8List(data.offsetInBytes,data.lengthInBytes);}finally{image.dispose();}}
    finally{picture.dispose();}
  }
  Future<Uint8List> document()async{
    final list=pages.where(selected.contains).toList();if(list.isEmpty)throw StateError('حدد صفحة واحدة على الأقل');
    if(tiles>1&&list.length!=1)throw StateError('اختر صفحة واحدة لتقسيم الملصق');
    final mark=await watermarkBytes(),doc=pw.Document(compress:true);
    final watermarkImage=mark==null?null:pw.MemoryImage(mark);
    final raster=<Uint8List>[];
    for(final p in list){raster.add(await compute(rasterJpeg,(bytes:p.bytes,turns:p.turns,quality:quality)));}
    var page=0;
    void add(PdfPageFormat format,pw.Widget content){
      final n=++page;
      doc.addPage(pw.Page(pageFormat:format,margin:pw.EdgeInsets.zero,build:(_)=>pw.Stack(children:[
        pw.Positioned(left:0,top:0,child:pw.SizedBox(width:format.width,height:format.height,child:content)),
        if(watermarkImage!=null)pw.Positioned(left:format.width*.1,top:format.height*.43,child:pw.SizedBox(width:format.width*.8,height:format.height*.14,child:pw.Image(watermarkImage,fit:pw.BoxFit.contain))),
        if(numbers)pw.Positioned(left:format.width*.45,bottom:9,child:pw.Container(color:PdfColors.white,padding:const pw.EdgeInsets.all(3),child:pw.Text(n.toString(),style:const pw.TextStyle(fontSize:10))))
      ])));
    }
    pw.Widget image(int index)=>index<0?pw.SizedBox():pw.Image(pw.MemoryImage(raster[index]),fit:pw.BoxFit.contain);
    if(booklet){
      final order=bookletOrder(list.length);
      for(var i=0;i<order.length;i+=2){
        final left=order[i],right=order[i+1];
        add(PdfPageFormat.a4.landscape,pw.Row(children:[pw.Expanded(child:image(left)),pw.Expanded(child:image(right))]));
      }
    }else if(tiles>1){
      for(final bytes in await compute(posterTiles,(bytes:raster.first,tiles:tiles,quality:quality))){
        add(PdfPageFormat.a4,pw.Image(pw.MemoryImage(bytes),fit:pw.BoxFit.contain));
      }
    }else{
      for(var i=0;i<list.length;i++){final p=list[i],rotated=p.turns.isOdd;
        add(PdfPageFormat(rotated?p.height:p.width,rotated?p.width:p.height),image(i));
      }
    }
    return doc.save();
  }
  Future<void> output(String action)async{
    final data=await document();
    if(action=='print'){await Printing.layoutPdf(name:'Taba-PDF',onLayout:(_)=>data,dynamicLayout:false);}
    else if(action=='share'){await Printing.sharePdf(bytes:data,filename:'Taba-PDF.pdf');}
    else{final path=await FilePicker.platform.saveFile(dialogTitle:'حفظ الصفحات المحددة',fileName:'Taba-PDF.pdf',type:FileType.custom,allowedExtensions:['pdf'],bytes:data);if(path!=null&&mounted)ScaffoldMessenger.of(context).showSnackBar(const SnackBar(content:Text('تم حفظ PDF')));}
  }
  Future<void> saveImage()async{
    if(selected.length!=1)throw StateError('حدد صفحة واحدة لتصديرها صورة');
    final p=selected.first,bytes=await compute(rasterJpeg,(bytes:p.bytes,turns:p.turns,quality:quality));
    await FilePicker.platform.saveFile(dialogTitle:'حفظ الصورة',fileName:'Taba-page.jpg',type:FileType.custom,allowedExtensions:['jpg'],bytes:bytes);
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('أدوات PDF')),body:SafeArea(child:ListView(padding:const EdgeInsets.all(16),children:[
    if(busy)const LinearProgressIndicator(),
    if(error!=null)Text(error!,style:TextStyle(color:Theme.of(context).colorScheme.error)),
    const Text('أدوات مخصصة للمستندات المصورة. يعاد تصيير صفحات PDF إلى صور، لذلك لا تحتفظ بالنص القابل للتحديد أو الروابط أو التوقيعات الرقمية.'),
    const SizedBox(height:12),
    DropdownButtonFormField<int>(initialValue:dpi,decoration:const InputDecoration(labelText:'دقة الاستيراد DPI'),items:[for(final n in [120,180,240,300])DropdownMenuItem(value:n,child:Text(n.toString()))],onChanged:busy?null:(v)=>setState(()=>dpi=v!)),
    const SizedBox(height:8),FilledButton.icon(onPressed:busy?null:()=>run(import),icon:const Icon(Icons.add),label:const Text('إضافة ملفات PDF أو صور')),
    CheckboxListTile(title:Text('تحديد كل الصفحات · '+selected.length.toString()+' / '+pages.length.toString()),value:pages.isNotEmpty&&selected.length==pages.length,onChanged:busy||pages.isEmpty?null:(v)=>setState((){selected.clear();if(v==true)selected.addAll(pages);})),
    for(var i=0;i<pages.length;i++)Card(child:Column(children:[
      CheckboxListTile(value:selected.contains(pages[i]),onChanged:busy?null:(v)=>setState((){if(v==true){selected.add(pages[i]);}else{selected.remove(pages[i]);}}),title:Text('صفحة '+(i+1).toString()),subtitle:Text(pages[i].title,maxLines:1,overflow:TextOverflow.ellipsis),secondary:SizedBox(width:48,height:58,child:RotatedBox(quarterTurns:pages[i].turns,child:Image.memory(pages[i].bytes,cacheWidth:160,fit:BoxFit.contain)))),
      Row(mainAxisAlignment:MainAxisAlignment.spaceEvenly,children:[
        IconButton(tooltip:'نقل للأعلى',onPressed:busy||i==0?null:()=>move(i,-1),icon:const Icon(Icons.arrow_upward)),
        IconButton(tooltip:'نقل للأسفل',onPressed:busy||i==pages.length-1?null:()=>move(i,1),icon:const Icon(Icons.arrow_downward)),
        IconButton(tooltip:'تدوير',onPressed:busy?null:()=>rotate(i),icon:const Icon(Icons.rotate_right)),
        IconButton(tooltip:'حذف الصفحة',onPressed:busy?null:()=>setState(()=>selected.remove(pages.removeAt(i))),icon:const Icon(Icons.delete_outline))
      ])
    ])),
    Card(child:Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
      Text('جودة الضغط: '+quality.toString()+'%',style:Theme.of(context).textTheme.titleMedium),
      Slider(value:quality.toDouble(),min:35,max:95,divisions:12,onChanged:busy?null:(v)=>setState(()=>quality=v.round())),
      SwitchListTile(title:const Text('ترقيم الصفحات'),value:numbers,onChanged:busy?null:(v)=>setState(()=>numbers=v)),
      TextField(controller:watermark,maxLength:60,enabled:!busy,decoration:const InputDecoration(labelText:'علامة مائية اختيارية')),
      SwitchListTile(title:const Text('توزيع كتيب A4'),subtitle:const Text('اطبع على الوجهين مع قلب الحافة القصيرة حسب إعدادات الطابعة'),value:booklet,onChanged:busy?null:(v)=>setState((){booklet=v;if(v)tiles=1;})),
      DropdownButtonFormField<int>(initialValue:tiles,decoration:const InputDecoration(labelText:'تقسيم الملصق'),items:const [DropdownMenuItem(value:1,child:Text('دون تقسيم')),DropdownMenuItem(value:2,child:Text('٢ × ٢')),DropdownMenuItem(value:3,child:Text('٣ × ٣'))],onChanged:busy||booklet?null:(v)=>setState(()=>tiles=v!))
    ]))),
    const SizedBox(height:10),FilledButton.icon(onPressed:busy||selected.isEmpty?null:()=>run(()=>output('save')),icon:const Icon(Icons.save_outlined),label:const Text('حفظ PDF للصفحات المحددة')),
    OutlinedButton.icon(onPressed:busy||selected.isEmpty?null:()=>run(()=>output('print')),icon:const Icon(Icons.print_outlined),label:const Text('طباعة')),
    OutlinedButton.icon(onPressed:busy||selected.isEmpty?null:()=>run(()=>output('share')),icon:const Icon(Icons.share_outlined),label:const Text('مشاركة PDF')),
    OutlinedButton.icon(onPressed:busy||selected.length!=1?null:()=>run(saveImage),icon:const Icon(Icons.image_outlined),label:const Text('استخراج الصفحة بصيغة JPG')),
  ])));
}
''')
write('test/studio_layers_pdf_test.dart','''import 'package:flutter_test/flutter_test.dart';
import 'package:taba/model.dart';
import 'package:taba/pdf_tools.dart';
void main(){
  test('Layer metadata round trips, older projects stay visible and unlocked',(){
    const layer=Piece(id:'x',source:'s',result:'r',kind:'text',label:'نص',locked:true,hidden:true,argb:0xff195d49);
    final restored=Piece.fromJson(layer.toJson());
    expect(restored.toJson(),layer.toJson());
    final old=layer.toJson()..remove('kind')..remove('label')..remove('locked')..remove('hidden')..remove('argb');
    expect(Piece.fromJson(old).kind,'image');expect(Piece.fromJson(old).hidden,isFalse);
    expect(layer.copy(source:'new',locked:false).source,'new');
  });
  test('Batch tone does not override crop, rotation or curvature',(){
    const original=EditSpec(angle:90,curvature:.4);
    final tone=original.toneFrom(const EditSpec(exposure:1,shadow:true));
    expect(tone.angle,90);expect(tone.curvature,.4);expect(tone.exposure,1);expect(tone.shadow,isTrue);
  });
  test('Booklet ordering pads to four and keeps each page exactly once',(){
    expect(bookletOrder(4),[3,0,1,2]);
    expect(bookletOrder(5),[-1,0,1,-1,-1,2,3,4]);
    expect(bookletOrder(0),isEmpty);
  });
}
''')


# Studio 2: on-device live camera with a conservative stability gate and quality feedback.
s=(root/'pubspec.yaml').read_text()
s=replace(s,'version: 1.2.4+8','version: 2.0.0-dev.2+9')
s=replace(s,'  image_picker: 1.1.2','  image_picker: 1.1.2\n  camera: 0.11.2+1')
write('pubspec.yaml',s)
s=(root/'tool/bootstrap_android.sh').read_text()
s=replace(s,'p.write_text(s)','''if 'android.permission.CAMERA' not in s:
    s=s.replace('<application','<uses-permission android:name="android.permission.CAMERA" />\\n    <uses-feature android:name="android.hardware.camera" android:required="false" />\\n    <application',1)
p.write_text(s)
gradle=Path('android/app/build.gradle.kts')
g=gradle.read_text()
g=g.replace('minSdk = flutter.minSdkVersion','minSdk = maxOf(flutter.minSdkVersion, 24)')
gradle.write_text(g)''')
write('tool/bootstrap_android.sh',s)
write('lib/scan_quality.dart','''import 'dart:math' as math;
import 'package:flutter/foundation.dart';
import 'package:image/image.dart' as im;
import 'engine.dart';

class ScanQuality {
  final double mean,contrast,sharpness,coverage;
  const ScanQuality(this.mean,this.contrast,this.sharpness,this.coverage);
  bool get dark=>mean<45;
  bool get blank=>contrast<14&&mean>175;
  bool get blurred=>contrast>24&&sharpness<2.1;
  bool get document=>coverage>=.19&&coverage<=.93&&contrast>=23&&!dark;
  String get warning=>dark?'الإضاءة ضعيفة':blank?'تبدو الصفحة فارغة':blurred?'قد تكون الصورة غير واضحة':'';
}
ScanQuality assessLuma(Uint8List pixels,int w,int h){
  if(w<3||h<3||pixels.length!=w*h)return const ScanQuality(0,0,0,0);
  final sorted=pixels.toList()..sort();
  final lo=sorted[(sorted.length*.05).floor()],hi=sorted[(sorted.length*.95).floor()];
  final edges=<int>[for(var x=0;x<w;x++)... [pixels[x],pixels[(h-1)*w+x]],for(var y=1;y<h-1;y++)... [pixels[y*w],pixels[y*w+w-1]]]..sort();
  final border=edges[edges.length~/2];
  final threshold=math.max(17.0,math.min(40.0,(hi-lo)*.22));
  var sum=0,different=0;double lap=0;
  for(var y=0;y<h;y++){for(var x=0;x<w;x++){
    final p=pixels[y*w+x];sum+=p;
    if((p-border).abs()>threshold)different++;
    if(x>0&&x<w-1&&y>0&&y<h-1)lap+=(4*p-pixels[y*w+x-1]-pixels[y*w+x+1]-pixels[(y-1)*w+x]-pixels[(y+1)*w+x]).abs();
  }}
  return ScanQuality(sum/pixels.length,(hi-lo).toDouble(),lap/((w-2)*(h-2)),different/pixels.length);
}
double frameDifference(Uint8List a,Uint8List b){
  if(a.length!=b.length||a.isEmpty)return 255;
  var sum=0;for(var i=0;i<a.length;i++){sum+=(a[i]-b[i]).abs();}
  return sum/a.length;
}
ScanQuality assessCaptured(Uint8List bytes){
  final raw=decode(bytes),s=im.copyResize(raw,width:raw.width>=raw.height?320:null,height:raw.height>raw.width?320:null);
  final p=Uint8List(s.width*s.height);
  for(var y=0;y<s.height;y++){for(var x=0;x<s.width;x++){p[y*s.width+x]=s.getPixel(x,y).luminance.round().clamp(0,255);}}
  return assessLuma(p,s.width,s.height);
}
''')
write('lib/scanner.dart','''import 'dart:async';
import 'dart:io';
import 'dart:math' as math;
import 'package:camera/camera.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'scan_quality.dart';

class ScanCapture {
  final Uint8List? bytes;
  final bool useSystem;
  const ScanCapture(this.bytes):useSystem=false;
  const ScanCapture.systemCamera():bytes=null,useSystem=true;
}
class LiveScanner extends StatefulWidget {
  final String title;
  final int quality;
  final bool document;
  const LiveScanner({super.key,required this.title,required this.quality,required this.document});
  @override State<LiveScanner> createState()=>_LiveScannerState();
}
class _LiveScannerState extends State<LiveScanner> with WidgetsBindingObserver {
  CameraController? controller;
  bool starting=false,capturing=false,automatic=false,torch=false,streamAvailable=true;
  double minZoom=1,maxZoom=1,zoom=1;
  String? error;
  String status='وجّه الكاميرا نحو الورقة';
  ScanQuality? frameQuality;
  Uint8List? previous;
  int stable=0,epoch=0;
  DateTime lastFrame=DateTime.fromMillisecondsSinceEpoch(0);
  @override void initState(){super.initState();WidgetsBinding.instance.addObserver(this);unawaited(initialize());}
  @override void dispose(){WidgetsBinding.instance.removeObserver(this);epoch++;final c=controller;controller=null;if(c!=null)unawaited(c.dispose());super.dispose();}
  @override void didChangeAppLifecycleState(AppLifecycleState state){
    final c=controller;
    if(state==AppLifecycleState.resumed){if(c==null&&!starting)unawaited(initialize());}
    else if((state==AppLifecycleState.inactive||state==AppLifecycleState.paused||state==AppLifecycleState.detached)&&c!=null&&c.value.isInitialized){
      epoch++;controller=null;stable=0;previous=null;
      unawaited(c.dispose());if(mounted)setState((){torch=false;starting=false;});
    }
  }
  Future<void> initialize()async{
    if(starting||controller!=null)return;
    final token=++epoch;setState((){starting=true;error=null;streamAvailable=true;});
    CameraController? c;
    try{
      final cameras=await availableCameras();
      if(cameras.isEmpty)throw StateError('لا توجد كاميرا متاحة');
      final back=cameras.firstWhere((a)=>a.lensDirection==CameraLensDirection.back,orElse:()=>cameras.first);
      c=CameraController(back,widget.quality>=4200?ResolutionPreset.max:widget.quality>=3000?ResolutionPreset.ultraHigh:ResolutionPreset.veryHigh,enableAudio:false,imageFormatGroup:ImageFormatGroup.yuv420);
      await c.initialize();
      if(!mounted||token!=epoch){await c.dispose();return;}
      var low=1.0,high=1.0;
      try{low=await c.getMinZoomLevel();high=math.min(8.0,await c.getMaxZoomLevel());}catch(_){}
      if(!mounted||token!=epoch){await c.dispose();return;}
      final ready=c;
      setState((){controller=ready;minZoom=low;maxZoom=math.max(low,high);zoom=low;starting=false;});
      await startStream();
    }catch(e){
      if(c!=null&&controller!=c){try{await c.dispose();}catch(_){}}
      if(mounted&&token==epoch)setState((){starting=false;error='تعذر تشغيل الكاميرا الداخلية: '+e.toString();});
    }
  }
  Future<void> startStream()async{
    final c=controller;if(c==null||!c.value.isInitialized||c.value.isStreamingImages)return;
    try{await c.startImageStream(onFrame);}
    catch(_){if(mounted)setState((){streamAvailable=false;automatic=false;status='المسح اليدوي متاح؛ بث المعاينة غير مدعوم على هذا الجهاز';});}
  }
  void onFrame(CameraImage frame){
    if(!mounted||capturing||controller==null||frame.planes.isEmpty)return;
    final now=DateTime.now();if(now.difference(lastFrame).inMilliseconds<230)return;lastFrame=now;
    final plane=frame.planes.first,step=plane.bytesPerPixel??1;
    const w=48,h=36;
    final bytes=Uint8List(w*h);
    for(var y=0;y<h;y++){final row=(y*(frame.height-1)~/ (h-1))*plane.bytesPerRow;for(var x=0;x<w;x++){
      final index=row+(x*(frame.width-1)~/(w-1))*step;
      if(index>=plane.bytes.length)return;bytes[y*w+x]=plane.bytes[index];
    }}
    final quality=assessLuma(bytes,w,h),diff=previous==null?255.0:frameDifference(previous!,bytes);
    previous=bytes;
    final ready=quality.document&&!quality.blurred;
    stable=ready&&diff<3.8?stable+1:0;
    setState((){frameQuality=quality;status=quality.dark?'زد الإضاءة':!widget.document?'اضغط زر الالتقاط':!quality.document?'أظهر حدود الورقة كاملة':stable>=4?'الورقة ثابتة':'ثبّت الهاتف';});
    if(automatic&&widget.document&&stable>=5&&ready){stable=0;unawaited(capture());}
  }
  Future<void> capture()async{
    final c=controller;if(c==null||capturing||!c.value.isInitialized)return;
    setState((){capturing=true;status='التقاط الصورة';});
    var accepted=false;
    try{
      if(c.value.isStreamingImages)await c.stopImageStream();
      final file=await c.takePicture();
      Uint8List bytes;
      try{bytes=await file.readAsBytes();}finally{try{await File(file.path).delete();}catch(_){}}
      if(!mounted||controller!=c)return;
      final quality=await compute(assessCaptured,bytes);
      if(!mounted||controller!=c)return;
      final warning=quality.blank&&!widget.document?'':quality.warning;
      if(warning.isNotEmpty){
        final keep=await showDialog<bool>(context:context,builder:(ctx)=>AlertDialog(title:Text(warning),content:const Text('يمكنك إعادة الالتقاط أو اعتماد الصورة كما هي.'),actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('إعادة الالتقاط')),FilledButton(onPressed:()=>Navigator.pop(ctx,true),child:const Text('اعتماد'))]));
        if(keep!=true){if(mounted)setState(()=>automatic=false);return;}
      }
      if(!mounted)return;accepted=true;Navigator.pop(context,ScanCapture(bytes));
    }catch(e){if(mounted)setState((){status='تعذر الالتقاط: '+e.toString();automatic=false;});}
    finally{
      if(mounted&&!accepted){setState((){capturing=false;stable=0;previous=null;});await startStream();}
    }
  }
  Future<void> toggleTorch()async{
    final c=controller;if(c==null||capturing)return;
    try{await c.setFlashMode(torch?FlashMode.off:FlashMode.torch);if(mounted)setState(()=>torch=!torch);}
    catch(_){if(mounted)setState(()=>status='الفلاش غير متاح على هذه الكاميرا');}
  }
  Future<void> focus(Offset point)async{
    final c=controller;if(c==null||capturing)return;
    try{if(c.value.focusPointSupported)await c.setFocusPoint(point);if(c.value.exposurePointSupported)await c.setExposurePoint(point);}
    catch(_){if(mounted)setState(()=>status='التركيز اليدوي غير مدعوم');}
  }
  Future<void> applyZoom(double value)async{
    final c=controller;if(c==null||capturing)return;
    try{await c.setZoomLevel(value);}catch(_){if(mounted)setState(()=>status='تعذر تغيير التقريب');}
  }
  @override Widget build(BuildContext context){
    final c=controller,ready=c!=null&&c.value.isInitialized;
    return Scaffold(appBar:AppBar(title:Text(widget.title),actions:[IconButton(tooltip:'الكاميرا الأصلية',onPressed:capturing?null:()=>Navigator.pop(context,const ScanCapture.systemCamera()),icon:const Icon(Icons.camera_alt_outlined))]),body:SafeArea(child:Column(children:[
      Expanded(child:ColoredBox(color:Colors.black,child:Center(child:ready?CameraPreview(c,child:LayoutBuilder(builder:(ctx,b)=>GestureDetector(behavior:HitTestBehavior.opaque,onTapDown:(d)=>focus(Offset((d.localPosition.dx/b.maxWidth).clamp(0.0,1.0),(d.localPosition.dy/b.maxHeight).clamp(0.0,1.0))),child:CustomPaint(painter:_ScanGuide(stable>=4),child:const SizedBox.expand())))):starting?const CircularProgressIndicator():Padding(padding:const EdgeInsets.all(20),child:Column(mainAxisSize:MainAxisSize.min,children:[Text(error??'الكاميرا غير متاحة',style:const TextStyle(color:Colors.white),textAlign:TextAlign.center),const SizedBox(height:12),OutlinedButton(onPressed:()=>initialize(),child:const Text('إعادة المحاولة')),OutlinedButton(onPressed:()=>Navigator.pop(context,const ScanCapture.systemCamera()),child:const Text('استخدام كاميرا الهاتف'))]))))),
      if(capturing)const LinearProgressIndicator(),
      Padding(padding:const EdgeInsets.symmetric(horizontal:12,vertical:4),child:Column(children:[
        Text(status,textAlign:TextAlign.center),
        if(frameQuality!=null&&widget.document)LinearProgressIndicator(value:math.min(1.0,stable/5),minHeight:3),
        if(widget.document)SwitchListTile(contentPadding:EdgeInsets.zero,title:const Text('التقاط تلقائي عند الثبات'),subtitle:const Text('عند ظهور حدود الورقة؛ يمكنك الالتقاط يدوياً دائماً'),value:automatic,onChanged:!ready||!streamAvailable||capturing?null:(v)=>setState((){automatic=v;stable=0;})),
        if(maxZoom>minZoom)Row(children:[const Icon(Icons.zoom_in),Expanded(child:Slider(value:zoom.clamp(minZoom,maxZoom),min:minZoom,max:maxZoom,onChanged:!ready||capturing?null:(v)=>setState(()=>zoom=v),onChangeEnd:applyZoom)),Text(zoom.toStringAsFixed(1)+'×')]),
        Row(mainAxisAlignment:MainAxisAlignment.spaceEvenly,children:[
          IconButton.filledTonal(tooltip:'الفلاش',onPressed:!ready||capturing?null:toggleTorch,icon:Icon(torch?Icons.flash_on:Icons.flash_off)),
          FilledButton.icon(onPressed:!ready||capturing?null:capture,icon:const Icon(Icons.camera),label:const Text('التقاط')),
          IconButton.filledTonal(tooltip:'كاميرا النظام',onPressed:capturing?null:()=>Navigator.pop(context,const ScanCapture.systemCamera()),icon:const Icon(Icons.switch_camera_outlined))
        ]),const SizedBox(height:8)
      ]))
    ])));
  }
}
class _ScanGuide extends CustomPainter{
  final bool ready;const _ScanGuide(this.ready);
  @override void paint(Canvas canvas,Size size){
    final rect=Rect.fromLTWH(size.width*.10,size.height*.10,size.width*.80,size.height*.80);
    final pen=Paint()..color=ready?Colors.greenAccent:Colors.white70..strokeWidth=3..style=PaintingStyle.stroke;
    canvas.drawRRect(RRect.fromRectAndRadius(rect,const Radius.circular(16)),pen);
  }
  @override bool shouldRepaint(covariant _ScanGuide old)=>ready!=old.ready;
}
''')
s=(root/'lib/main.dart').read_text()
s=replace(s,"import 'pdf_tools.dart';","import 'pdf_tools.dart';\nimport 'scanner.dart';")
s=replace(s,'''      final file=await ImagePicker().pickImage(source:ImageSource.camera,maxWidth:qualityLimit.toDouble(),maxHeight:qualityLimit.toDouble(),imageQuality:qualityLimit==1600?88:95);
      if(file==null)return;
      final before=p.pieces.length;
      try{await addSource(await file.readAsBytes(),crop:crop,mode:mode);}finally{try{await File(file.path).delete();}catch(_){}}''','''      final captured=await Navigator.push<ScanCapture>(context,MaterialPageRoute(builder:(_)=>LiveScanner(title:scanTitle(mode),quality:qualityLimit,document:mode!=ScanMode.photo&&mode!=ScanMode.original&&mode!=ScanMode.book)));
      if(captured==null||!mounted)return;
      Uint8List? bytes=captured.bytes;
      if(captured.useSystem){
        final file=await ImagePicker().pickImage(source:ImageSource.camera,maxWidth:qualityLimit.toDouble(),maxHeight:qualityLimit.toDouble(),imageQuality:qualityLimit==1600?88:95);
        if(file==null)return;
        try{bytes=await file.readAsBytes();}finally{try{await File(file.path).delete();}catch(_){}}
      }
      if(bytes==null||!mounted)return;
      final before=p.pieces.length;
      await addSource(bytes,crop:crop,mode:mode);''')
write('lib/main.dart',s)
# A confidence-gated suggestion for the manual book dewarp control.
s=(root/'lib/engine.dart').read_text()
s+='''
double? estimateCurvature(ProcessRequest request){
  final crop=decode(processImage(ProcessRequest(request.bytes,EditSpec(quad:request.edit.quad))));
  final s=im.copyResize(crop,width:240);
  final h=s.height,w=s.width;if(h<55)return null;
  List<double> profile(double left,double right){
    final a=(w*left).round(),b=(w*right).round();
    final raw=List<double>.generate(h,(y){double sum=0;for(var x=a;x<b;x++){sum+=255-s.getPixel(x,y).luminance;}return sum/math.max(1,b-a);});
    return List<double>.generate(h,(y){
      final from=math.max(0,y-5),to=math.min(h-1,y+5);double avg=0;for(var i=from;i<=to;i++){avg+=raw[i];}
      return raw[y]-avg/(to-from+1);
    });
  }
  final a=profile(.10,.24),b=profile(.76,.90),center=profile(.42,.58);
  final edge=List<double>.generate(h,(i)=>(a[i]+b[i])/2);
  final maxShift=math.max(2,(h*.075).round()),start=(h*.20).round(),end=(h*.80).round();
  double correlation(int shift){
    double cross=0,aa=0,bb=0;
    for(var y=start;y<end;y++){final k=y+shift;if(k<0||k>=h)continue;final x=edge[y],z=center[k];cross+=x*z;aa+=x*x;bb+=z*z;}
    return aa<10||bb<10?0:cross/math.sqrt(aa*bb);
  }
  final base=correlation(0);double best=base;var shift=0;
  for(var i=-maxShift;i<=maxShift;i++){final score=correlation(i);if(score>best){best=score;shift=i;}}
  if(shift==0||best<.32||best-base<.12)return null;
  return (shift/(h*.055)).clamp(-1.0,1.0).toDouble();
}
'''
write('lib/engine.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,'  List<Offset> points(Size s)=>','''  Future<void> autoCurvature()async{
    if(thumb==null||busy)return;
    setState((){busy=true;previewError=null;});
    double? value;
    try{value=await compute(estimateCurvature,ProcessRequest(thumb!,spec));}
    catch(e){if(mounted)setState(()=>previewError='تعذر تقدير الانحناء: '+e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
    if(!mounted)return;
    if(value==null){setState(()=>previewError='لم يظهر انحناء موثوق. يمكنك ضبطه يدوياً.');return;}
    changeSpec(()=>spec=spec.copy(curvature:value));
  }
  List<Offset> points(Size s)=>''')
s=replace(s,"const Text('ضبط يدوي لتقويم انحناء سطور الكتاب، بعد ضبط إطار القص.'),","const Text('تقدير مساعد يعتمد على سطور النص؛ راجع النتيجة أو اضبطها يدوياً.'),\n      OutlinedButton.icon(onPressed:busy||thumb==null?null:autoCurvature,icon:const Icon(Icons.auto_fix_high),label:const Text('تقدير الانحناء'))," )
write('lib/editor.dart',s)
write('test/scan_quality_test.dart','''import 'package:flutter/foundation.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:taba/scan_quality.dart';
void main(){
  test('Document detection responds to a paper-shaped high contrast region',(){
    const w=48,h=36;final pixels=Uint8List(w*h)..fillRange(0,w*h,30);
    for(var y=6;y<30;y++){for(var x=8;x<40;x++){pixels[y*w+x]=220;}}
    final q=assessLuma(pixels,w,h);expect(q.document,isTrue);expect(q.dark,isFalse);
  });
  test('Frame difference distinguishes stable samples and movement',(){
    final a=Uint8List.fromList([0,10,20]),b=Uint8List.fromList([0,11,21]),c=Uint8List.fromList([100,90,80]);
    expect(frameDifference(a,b),lessThan(2));expect(frameDifference(a,c),greaterThan(40));
  });
  test('Blank and dark scans are identified without OCR',(){
    final blank=Uint8List(100)..fillRange(0,100,240),dark=Uint8List(100)..fillRange(0,100,15);
    expect(assessLuma(blank,10,10).blank,isTrue);expect(assessLuma(dark,10,10).dark,isTrue);
  });
}
''')
