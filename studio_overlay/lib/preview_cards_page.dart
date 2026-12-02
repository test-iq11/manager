import 'package:flutter/material.dart';
import 'preview_session.dart';
import 'preview_design_tokens.dart';
import 'studio.dart' show CardEditor;
import 'studio_cards.dart';

/// Operates on the same draft and full card editor used by the main Studio.
class PreviewCardsPage extends StatefulWidget {
  const PreviewCardsPage({super.key,required this.document,required this.scope});
  final Map<String,dynamic> document;
  final String scope;
  @override State<PreviewCardsPage> createState()=>_PreviewCardsPageState();
}
class _PreviewCardsPageState extends State<PreviewCardsPage> {
  late final session=DraftSession(widget.document);
  Map<String,dynamic> get doc=>session.document;
  String? error;
  void change(void Function(Map<String,dynamic>) mutate) {
    try {
      final next=doc;
      mutate(next);
      session.apply(next);
      setState(()=>error=null);
    }catch(e){setState(()=>error='$e');}
  }
  Future<void> edit([Map? item])async {
    final original=doc;
    final result=await Navigator.of(context).push<Map<String,dynamic>>(MaterialPageRoute(builder:(_)=>CardEditor(
      initial:item==null?DraftElements.blank(original):DraftElements.clone(item),
      pages:Map<String,dynamic>.from(original['customPages'] as Map? ?? {}))));
    if(result==null||!mounted)return;
    change((next){if(item==null){DraftElements.cards(next,widget.scope).add(result);}else{DraftElements.replace(next,result);}});
  }
  @override Widget build(BuildContext context) {
    final list=DraftElements.cards(doc,widget.scope);
    return Scaffold(
      appBar:AppBar(title:const Text('إدارة بطاقات المعاينة'),actions:[
        IconButton(tooltip:'تراجع',onPressed:session.canUndo?()=>setState((){session.undo();error=null;}):null,icon:const Icon(Icons.undo)),
        IconButton(tooltip:'إعادة',onPressed:session.canRedo?()=>setState((){session.redo();error=null;}):null,icon:const Icon(Icons.redo)),
      ]),
      body:Column(children:[
        Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
          Text('${list.length} بطاقة • ${targetLabels[widget.scope]??"الرئيسية"}',style:Theme.of(context).textTheme.titleLarge),
          const Text('اسحب مقبض الترتيب، واضغط البطاقة لتغيير المظهر أو الوجهة. البطاقات المخفية تبقى محفوظة.'),
          if(error!=null)Text(error!,style:TextStyle(color:Theme.of(context).colorScheme.error)),
          const SizedBox(height:8),
          FilledButton.tonalIcon(onPressed:()=>edit(),icon:const Icon(Icons.add),label:const Text('إضافة بطاقة')),
        ])),
        Expanded(child:ReorderableListView.builder(
          buildDefaultDragHandles:false,padding:const EdgeInsets.all(12),itemCount:list.length,
          onReorder:(a,b)=>change((next)=>DraftElements.move(next,widget.scope,a,b)),
          itemBuilder:(context,index){
            final row=list[index] as Map;
            final id=row['id'] as String;
            return StudioActionCard(key:ValueKey(id),title:row['title'] as String,
              subtitle:'${row["visible"]==true?"ظاهرة":"مخفية"} • ${targetLabels[row["target"]]??row["target"]}',
              icon:studioIcons[row['icon']]??Icons.apps,accent:cardColor(row),onTap:()=>edit(row),
              trailing:Row(mainAxisSize:MainAxisSize.min,children:[
                IconButton(tooltip:'نسخ البطاقة',onPressed:()=>change((next)=>DraftElements.duplicate(next,widget.scope,id)),icon:const Icon(Icons.copy_outlined)),
                ReorderableDragStartListener(index:index,child:const Padding(padding:EdgeInsets.all(8),child:Icon(Icons.drag_handle))),
              ]));
          })),
      ]),
      bottomNavigationBar:SafeArea(child:Padding(padding:const EdgeInsets.all(12),child:FilledButton.icon(
        onPressed:()=>Navigator.pop(context,doc),icon:const Icon(Icons.check),label:const Text('تطبيق على المعاينة')))),
    );
  }
}

class StudioInventoryPage extends StatefulWidget {
  const StudioInventoryPage({super.key,required this.entries,required this.onChoose});
  final List<StudioEntry> entries;
  final ValueChanged<StudioEntry> onChoose;
  @override State<StudioInventoryPage> createState()=>_StudioInventoryPageState();
}
class _StudioInventoryPageState extends State<StudioInventoryPage>{
  String query='',scope='all',kind='all';
  @override Widget build(BuildContext context) {
    final sections=widget.entries.map((e)=>e.scope).toSet();
    final entries=widget.entries.where((e)=>(scope=='all'||e.scope==scope)&&
      (kind=='all'||(kind=='native'&&e.native)||(kind=='display'&&!e.native&&e.display))&&
      '${e.label} ${e.key}'.toLowerCase().contains(query.trim().toLowerCase())).toList();
    return Scaffold(appBar:AppBar(title:const Text('فهرس العناصر والمسارات')),
      body:Column(children:[
        Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
          Text('${widget.entries.length} مدخلاً مسجلاً • ${widget.entries.where((e)=>e.native).length} مساراً أصلياً'),
          const Text('هذا جرد للمسارات المسجلة، وليس شهادة اكتمال لكل عناصر الشاشات الداخلية.'),
          const SizedBox(height:8),
          TextField(onChanged:(v)=>setState(()=>query=v),decoration:const InputDecoration(labelText:'بحث بالاسم أو المعرّف',prefixIcon:Icon(Icons.search))),
          const SizedBox(height:8),
          DropdownButtonFormField<String>(initialValue:scope,isExpanded:true,decoration:const InputDecoration(labelText:'القسم'),
            items:[const DropdownMenuItem(value:'all',child:Text('جميع الأقسام')),for(final s in sections)DropdownMenuItem(value:s,child:Text(targetLabels[s]??s))],
            onChanged:(v){if(v!=null)setState(()=>scope=v);}),
          Wrap(spacing:6,children:[for(final e in {'all':'الكل','native':'مسارات أصلية','display':'عرض فقط'}.entries)
            ChoiceChip(label:Text(e.value),selected:kind==e.key,onSelected:(_)=>setState(()=>kind=e.key))]),
          Text('${entries.length} نتيجة'),
        ])),
        Expanded(child:ListView.builder(padding:const EdgeInsets.all(12),itemCount:entries.length,itemBuilder:(context,index){
          final e=entries[index];
          return StudioActionCard(title:e.label,subtitle:'${e.key} • ${e.native?"مسار أصلي مسجل":"عرض فقط"} • ${e.enabled?"مفعّل":"مخفي"}',
            icon:e.native?Icons.play_circle_outline:Icons.tune,accent:studioAccent(e.scope),
            onTap:e.display||e.enabled?()=>widget.onChoose(e):null);
        })),
      ]));
  }
}
