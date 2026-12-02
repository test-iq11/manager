"""Direct styling of registered, original native preview controls.
All anchors must match once. Preserve callbacks and private demo state.
"""
from pathlib import Path
import shutil,sys
root=Path(sys.argv[1]).resolve()
overlay=Path(__file__).resolve().parent
pending={}
def get(name):
    path=root/name
    if path not in pending:pending[path]=path.read_text(encoding='utf-8')
    return pending[path]
def rep(name,before,after):
    path=root/name;s=get(name)
    if s.count(before)!=1:raise SystemExit('Native element anchor mismatch: '+name+' / '+before[:110])
    pending[path]=s.replace(before,after,1)
def imp(name):
    s=get(name);a="import 'package:flutter/material.dart';"
    rep(name,a,a+"\nimport 'package:madrasati_cards/native_element.dart';")
def wrap_line(name,prefix,expr,id,title,tail=';',extra=''):
    s=get(name)
    matches=[line for line in s.splitlines() if line.lstrip().startswith(prefix)]
    if len(matches)!=1:raise SystemExit('Native element line mismatch: '+name+' / '+prefix)
    line=matches[0]
    if line.count(expr)!=1 or not line.endswith(tail):raise SystemExit('Native element expression mismatch: '+name+' / '+prefix)
    start=line.index(expr)
    rep(name,line,line[:start]+"NativeElement(id:"+id+",title:"+title+extra+",child:"+line[start:-len(tail)]+")"+tail)

p='lib/native_preview/native_section.dart';imp(p)
rep(p,"this.appearance=const {}});","this.appearance=const {},this.elementAppearance=const {},this.onElementAppearanceChanged,this.sharedEditor});")
rep(p,"  final Map<String,dynamic> appearance;","  final Map<String,dynamic> appearance,elementAppearance;\n  final ValueChanged<Map<String,dynamic>>? onElementAppearanceChanged;\n  final NativeElementController? sharedEditor;")
rep(p,"  late final Future<Widget> content=buildNative();","  late final Future<Widget> content=buildNative();\n  late final NativeElementController editor=widget.sharedEditor??NativeElementController(widget.elementAppearance,onChanged:widget.onElementAppearanceChanged);\n  @override void dispose(){if(widget.sharedEditor==null)editor.dispose();super.dispose();}")
rep(p,"branch:widget.branch,appearance:widget.appearance)));","branch:widget.branch,appearance:widget.appearance,sharedEditor:editor)));")
rep(p,"    ThemeData styled(ThemeData base)=>AppearanceDesign.theme(base,widget.appearance,widget.scope);","""    ThemeData styled(ThemeData base){
      final accent=const {'schedule':Color(0xff356bd3),'records':Color(0xff168d73),'library':Color(0xffa66e20),'lists':Color(0xff8056c5),'questions':Color(0xffb74772),'khattati':Color(0xff168391),'notifications':Color(0xffb65e2c),'schoolTools':Color(0xff547eab)}[widget.scope]??base.colorScheme.primary;
      final colors=base.colorScheme;
      final outline=RoundedRectangleBorder(borderRadius:BorderRadius.circular(20),side:BorderSide(color:Color.alphaBlend(accent.withValues(alpha:.28),colors.outlineVariant)));
      final redesigned=base.copyWith(cardTheme:base.cardTheme.copyWith(color:Color.alphaBlend(accent.withValues(alpha:base.brightness==Brightness.dark ? 0.12 : 0.05),colors.surface),shape:outline,elevation:0),
        listTileTheme:base.listTileTheme.copyWith(shape:outline,contentPadding:const EdgeInsets.symmetric(horizontal:14,vertical:5)),
        inputDecorationTheme:base.inputDecorationTheme.copyWith(filled:true,border:OutlineInputBorder(borderRadius:BorderRadius.circular(16))),
        dialogTheme:base.dialogTheme.copyWith(shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(24))));
      return AppearanceDesign.theme(redesigned,widget.appearance,widget.scope);
    }""")
# Use the theme transform for Sajli too, retaining its existing Arabic font fallback.
rep(p,"return base.copyWith(textTheme:base.textTheme.apply(fontFamily:family,fontSizeFactor:scale));","return styled(base.copyWith(textTheme:base.textTheme.apply(fontFamily:family,fontSizeFactor:scale)));")
rep(p,"@override Widget build(BuildContext context)=>Scaffold(","@override Widget build(BuildContext context)=>NativeElementScope(controller:editor,child:Scaffold(")
rep(p,"actions:[IconButton(tooltip:'إغلاق المعاينة'","actions:[if(editor.editable)AnimatedBuilder(animation:editor,builder:(context,_)=>IconButton(tooltip:editor.editing?'إنهاء تحرير العناصر':'تحرير العناصر الأصلية',isSelected:editor.editing,onPressed:editor.toggle,icon:const Icon(Icons.edit_outlined),selectedIcon:const Icon(Icons.check))),IconButton(tooltip:'إغلاق المعاينة'")
rep(p,"body:Column(children:[Container(width:double.infinity,","body:Column(children:[AnimatedBuilder(animation:editor,builder:(context,_)=>editor.editing?Container(width:double.infinity,padding:const EdgeInsets.all(8),color:Theme.of(context).colorScheme.primaryContainer,child:const Text('وضع التحرير • اضغط أو اضغط مطولاً على العنصر المحدد بإطار. أوقف التحرير لتجربة وظيفته.')):const SizedBox.shrink()),Container(width:double.infinity,")
rep(p,"  );\n}\n","  ));\n}\n")

p='lib/section_preview.dart'
rep(p,"toolId:id,appearance:AppearanceDesign.read(document[AppearanceDesign.key]))","toolId:id,appearance:AppearanceDesign.read(document[AppearanceDesign.key]),elementAppearance:AppearanceDesign.readElements(document['elementAppearance']),onElementAppearanceChanged:widget.allowEditing?(value){final next=controlCopy(document);next['elementAppearance']=AppearanceDesign.readElements(value);applyDocument(next);}:null)")

p='lib/native_preview/schedule_lab.dart';imp(p)
wrap_line(p,"Widget count(","ListTile(","'native/schedule/count/'+(max==6?'cap':label.contains('الرياضيات')?'math':'arabic')","label",extra=",longPress:false")
rep(p,"FilledButton.icon(onPressed:busy?null:run,icon:const Icon(Icons.play_arrow),label:const Text('توزيع وتجربة القيود'))","NativeElement(id:'native/schedule/distribute',title:'توزيع وتجربة القيود',child:FilledButton.icon(onPressed:busy?null:run,icon:const Icon(Icons.play_arrow),label:const Text('توزيع وتجربة القيود')))")
for key,title in [('sixth','الصف السادس'),('twoSections','إضافة شعبة ثانية'),('qualified','معلم مؤهل لتدريس الرياضيات'),('blocked','منع الرياضيات في الحصة الأولى'),('repeat','السماح بالتكرار حسب المحرك')]:
    wrap_line(p,"SwitchListTile(title:const Text('"+title+"')","SwitchListTile(","'native/schedule/"+key+"'","'"+title+"'",tail=',',extra=",longPress:false")
wrap_line(p,"DropdownButtonFormField<String>(initialValue:preference","DropdownButtonFormField<String>(","'native/schedule/preference'","'أولوية التوزيع'",tail=',',extra=",longPress:false")

p='lib/native_preview/bell_lab.dart';imp(p)
rep(p,"for(var i=0;i<data.week[day].length;i++)LessonTile(lesson:data.week[day][i],index:i,color:const Color(0xff087451),date:date,now:now,onTap:()=>edit(i),onActions:()=>edit(i),dark:Theme.of(context).brightness==Brightness.dark),","for(var i=0;i<data.week[day].length;i++)NativeElement(id:'native/notifications/lesson',title:'بطاقة الحصة',child:LessonTile(lesson:data.week[day][i],index:i,color:const Color(0xff087451),date:date,now:now,onTap:()=>edit(i),onActions:()=>edit(i),dark:Theme.of(context).brightness==Brightness.dark)),")
rep(p,"SwitchListTile(title:const Text('يوم دوام في التجربة'),value:data.work[day],onChanged:(v)=>setState(()=>data.work[day]=v))","NativeElement(id:'native/notifications/workday',title:'يوم دوام',longPress:false,child:SwitchListTile(title:const Text('يوم دوام في التجربة'),value:data.work[day],onChanged:(v)=>setState(()=>data.work[day]=v)))")
rep(p,"DropdownButton<int>(value:day,isExpanded:true,items:[for(var i=0;i<7;i++)DropdownMenuItem(value:i,child:Text(bell.weekdays[i]))],onChanged:(v){if(v!=null)setState(()=>day=v);})","NativeElement(id:'native/notifications/day',title:'يوم الأسبوع',longPress:false,child:DropdownButton<int>(value:day,isExpanded:true,items:[for(var i=0;i<7;i++)DropdownMenuItem(value:i,child:Text(bell.weekdays[i]))],onChanged:(v){if(v!=null)setState(()=>day=v);}))")

p='lib/native_preview/teacher_hub.dart';imp(p)
rep(p,"_action(context,FunctionConfig(widget.design).label(e.$1,e.$2),e.$3,e.$4,e.$5),","NativeElement(id:'native/schoolTools/'+e.$1,title:e.$2,child:_action(context,FunctionConfig(widget.design).label(e.$1,e.$2),e.$3,e.$4,e.$5)),")
rep(p,"FilledButton.icon(onPressed: _addTask, icon: const Icon(Icons.add, size: 17),\n            label: const Text('مهمة جديدة')),","NativeElement(id:'native/schoolTools/addTask',title:'مهمة جديدة',child:FilledButton.icon(onPressed: _addTask, icon: const Icon(Icons.add, size: 17),\n            label: const Text('مهمة جديدة'))),")
# Actual cards in the teacher center, not an extra dashboard.
rep(p,"return Material(color: colors.surface, borderRadius: BorderRadius.circular(17),","return Material(color: Color.alphaBlend(tone.withValues(alpha:Theme.of(context).brightness==Brightness.dark ? 0.16 : 0.07),colors.surface), borderRadius: BorderRadius.circular(20),")

p='lib/native_preview/qawaemi/main.dart';imp(p)
rep(p,"return Padding(padding:const EdgeInsets.only(top:12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(label,style:TextStyle(fontWeight:FontWeight.w600,fontSize:13,color:Theme.of(context).colorScheme.onSurfaceVariant)),const SizedBox(height:6),TextField(controller:c,keyboardType:numeric?TextInputType.number:lines>1?TextInputType.multiline:TextInputType.text,maxLines:lines,inputFormatters:[ArabicDigits()],decoration:InputDecoration(hintText:placeholder),onChanged:(s)=>setField(key,s))]));}","return NativeElement(id:'native/lists/field/'+key,title:label,longPress:false,child:Padding(padding:const EdgeInsets.only(top:12),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[Text(label,style:TextStyle(fontWeight:FontWeight.w600,fontSize:13,color:Theme.of(context).colorScheme.onSurfaceVariant)),const SizedBox(height:6),TextField(controller:c,keyboardType:numeric?TextInputType.number:lines>1?TextInputType.multiline:TextInputType.text,maxLines:lines,inputFormatters:[ArabicDigits()],decoration:InputDecoration(hintText:placeholder),onChanged:(s)=>setField(key,s))])));}")
rep(p,"=>choiceField<String>(context,label,options,v[key],(x)=>setField(key,x),labels:labels);","=>NativeElement(id:'native/lists/select/'+key,title:label,longPress:false,child:choiceField<String>(context,label,options,v[key],(x)=>setField(key,x),labels:labels));")
# Keep the real hub navigation and original IDs based on destination + index.
wrap_line(p,"Widget hubCard(","Material(","'native/lists/hub/'+destination.toString()+'/'+i.toString()","item.$1")
rep(p,"border:Border.all(color:const Color(0xffdce6df))","border:Border.all(color:Theme.of(context).colorScheme.outlineVariant)")

p='lib/native_preview/asilati/main.dart';imp(p)
wrap_line(p,"Widget workCard(","Material(","'native/questions/tool/'+m.key","m.title")
p='lib/native_preview/asilati/ui.dart'
# Improve the original inner editors' common panels while keeping their content.
rep(p,"borderRadius:BorderRadius.circular(19),boxShadow:","borderRadius:BorderRadius.circular(22),boxShadow:")

p='lib/native_preview/khattati/planner.dart';imp(p)
rep(p,"  Widget item(Obj p) => Card(","  Widget item(Obj p) => NativeElement(id:'native/khattati/lesson',title:'بطاقة الدرس',child:Card(")
rep(p,"      onTap: () => open(p),\n    ),\n  );","      onTap: () => open(p),\n    ),\n  ));")
rep(p,"  Widget select() => Wrap(","  Widget select() => NativeElement(id:'native/khattati/gradeSection',title:'الصف والشعبة',longPress:false,child:Wrap(")
rep(p,"    ],\n  );\n  Widget item(Obj p)","    ],\n  ));\n  Widget item(Obj p)")
rep(p,"    margin: const EdgeInsets.symmetric(vertical: 5),\n    child: Padding(padding: const EdgeInsets.all(14), child: w),","    margin: const EdgeInsets.symmetric(vertical: 6),\n    child: Padding(padding: const EdgeInsets.all(16), child: w),")

p='preview_modules/sajli/lib/main.dart';imp(p)
rep(p,"  Widget searchBox() => TextField(","  Widget searchBox() => NativeElement(id:'native/records/search',title:'بحث عن تلميذ',longPress:false,child:TextField(")
rep(p,"      hintText: 'بحث عن تلميذ',\n    ),\n  );","      hintText: 'بحث عن تلميذ',\n    ),\n  ));")
rep(p,"  }) => IconButton(\n    key: ValueKey('${insideCard ? 'follow-profile' : 'profile'}-${id(s)}'),","  }) => NativeElement(id:insideCard?'native/records/followProfile':'native/records/profile',title:'فتح ملف التلميذ',child:IconButton(\n    key: ValueKey('${insideCard ? 'follow-profile' : 'profile'}-${id(s)}'),")
rep(p,"    onPressed: () => studentProfile(context, s),\n  );","    onPressed: () => studentProfile(context, s),\n  ));")
rep(p,"borderRadius: BorderRadius.circular(10)),\n        enabledBorder:","borderRadius: BorderRadius.circular(16)),\n        enabledBorder:")

p='preview_modules/library/lib/user/user_library_app.dart';imp(p)
rep(p,"    VoidCallback action,\n  ) => Card(","    VoidCallback action,\n  ) => NativeElement(id:symbol==Icons.download_outlined?'native/library/downloads':'native/library/review',title:title,child:Card(")
rep(p,"  );\n\n  Widget _iconTile(IconData symbol","  ));\n\n  Widget _iconTile(IconData symbol")
rep(p,"return _catalogCard(LibraryCatalog.name(stage),'${grades.length} صفوف · $books كتب',","return NativeElement(id:'native/library/stage',title:'بطاقة المرحلة',child:_catalogCard(LibraryCatalog.name(stage),'${grades.length} صفوف · $books كتب',")
rep(p,"header?null:()=>_go('grades',stageId:id),description:stage['description']?.toString());","header?null:()=>_go('grades',stageId:id),description:stage['description']?.toString()));")

for name in ('preview_modules/card_settings/lib/native_element.dart','test/native_element_test.dart'):
    if (root/name).exists() or not (overlay/name).is_file():raise SystemExit('Unexpected destination '+name)
for path,s in pending.items():path.write_text(s,encoding='utf-8')
for name in ('preview_modules/card_settings/lib/native_element.dart','test/native_element_test.dart'):
    shutil.copyfile(overlay/name,root/name)
print('Original native controls integrated in eight section previews; registered role styling and isolated draft persistence.')
