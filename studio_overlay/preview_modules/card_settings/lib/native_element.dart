import 'dart:convert';
import 'package:flutter/material.dart';

/// Manager-owned, local-only overrides. IDs refer to original control roles,
/// never student names, record contents or transient labels.
class NativeElementController extends ChangeNotifier {
  NativeElementController(Map<String,dynamic> initial,{this.onChanged})
      : _styles=_copy(initial);
  final ValueChanged<Map<String,dynamic>>? onChanged;
  Map<String,dynamic> _styles;
  bool _editing=false;
  bool get editable=>onChanged!=null;
  bool get editing=>editable&&_editing;
  static Map<String,dynamic> _copy(Map source)=>Map<String,dynamic>.from(jsonDecode(jsonEncode(source)) as Map);
  Map<String,dynamic> get snapshot=>_copy(_styles);
  Map<String,dynamic> style(String id)=>_copy(_styles[id] as Map? ?? {});
  void toggle(){if(!editable)return;_editing=!_editing;notifyListeners();}
  void setStyle(String id,Map<String,dynamic> style){
    if(!editable)throw StateError('المعاينة للقراءة فقط');
    if(!RegExp(r'^native/[A-Za-z0-9_:/-]{1,85}$').hasMatch(id))throw const FormatException('معرف عنصر غير صالح');
    for(final entry in style.entries){
      final value=entry.value;
      if(entry.key=='border'||entry.key=='foreground'||entry.key=='background'){
        if(value is! String||!RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(value))throw const FormatException('لون غير صالح');
      }else if(entry.key=='radius'||entry.key=='font'){
        if(value is! num||!value.isFinite||value<(entry.key=='font'?12:0)||value>(entry.key=='font'?24:36))throw const FormatException('قيمة غير صالحة');
      }else{throw const FormatException('خاصية غير مدعومة');}
    }
    final next=snapshot;
    if(style.isEmpty){next.remove(id);}else{next[id]=_copy(style);}
    if(next.length>600)throw const FormatException('بلغت المسودة حد العناصر');
    onChanged!(next);
    _styles=next;notifyListeners();
  }
}

class NativeElementScope extends InheritedNotifier<NativeElementController>{
  const NativeElementScope({super.key,required NativeElementController controller,required super.child}):super(notifier:controller);
  static NativeElementController? of(BuildContext context)=>context.dependOnInheritedWidgetOfExactType<NativeElementScope>()?.notifier;
}

class NativeElement extends StatelessWidget {
  const NativeElement({super.key,required this.id,required this.title,required this.child,this.longPress=true});
  final String id,title;
  final Widget child;
  final bool longPress;
  /// Derive a bounded stable ID from a control's static role/label, never
  /// from its entered value, a record identifier or a person's name.
  static String roleId(String scope,String kind,String label){
    var hash=0x811c9dc5;
    for(final unit in label.codeUnits){hash=((hash^unit)*0x01000193)&0xffffffff;}
    return 'native/$scope/$kind/${hash.toRadixString(16)}';
  }
  static const palette=<String,String>{
    '#176B59':'أخضر','#356BD3':'أزرق','#8056C5':'بنفسجي','#B74772':'وردي','#A66E20':'ذهبي','#168391':'فيروزي','#475569':'رمادي'
  };
  Color? _color(Object? hex)=>hex is String&&RegExp(r'^#[0-9A-Fa-f]{6}$').hasMatch(hex)?Color(0xff000000|int.parse(hex.substring(1),radix:16)):null;
  Future<void> _edit(BuildContext context,NativeElementController c)async{
    final draft=c.style(id);
    final result=await showDialog<Map<String,dynamic>>(context:context,builder:(dialog)=>StatefulBuilder(builder:(context,update){
      Widget colorChoice(String key,String label)=>Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text(label),Wrap(spacing:6,runSpacing:4,children:[
          ChoiceChip(label:const Text('افتراضي'),selected:draft[key]==null,onSelected:(_)=>update(()=>draft.remove(key))),
          for(final e in palette.entries)ChoiceChip(key:ValueKey('native-color-$key-${e.key.trim()}'),label:Text(e.value),avatar:CircleAvatar(backgroundColor:_color(e.key.trim()),radius:8),selected:draft[key]==e.key.trim(),onSelected:(_)=>update(()=>draft[key]=e.key.trim())),
        ])]);
      Widget number(String key,String label,double min,double max,double value)=>Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
        Row(children:[Expanded(child:Text(label)),TextButton(onPressed:()=>update(()=>draft.remove(key)),child:const Text('افتراضي'))]),
        Slider(value:(draft[key] as num?)?.toDouble()??value,min:min,max:max,divisions:(max-min).toInt(),label:'${draft[key]??value}',onChanged:(v)=>update(()=>draft[key]=v.round())),
      ]);
      return AlertDialog(title:Text(title),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,crossAxisAlignment:CrossAxisAlignment.start,children:[
        Text(id,style:Theme.of(context).textTheme.bodySmall),
        const Text('تُطبّق الخصائص على العنصر الأصلي داخل المعاينة. لا تتغير بياناته أو وظيفته. تتشارك العناصر المتكررة من النوع نفسه هذه الخصائص.'),
        const SizedBox(height:10),colorChoice('background','خلفية التحكم'),colorChoice('border','إطار العنصر'),colorChoice('foreground','لون التحكم والأيقونات الموروثة'),
        number('radius','استدارة الإطار',0,36,18),number('font','حجم النص النسبي',12,24,14),
      ])),actions:[
        TextButton(onPressed:()=>Navigator.pop(dialog),child:const Text('إلغاء')),
        TextButton(onPressed:()=>Navigator.pop(dialog,<String,dynamic>{}),child:const Text('استعادة الافتراضي')),
        FilledButton(onPressed:()=>Navigator.pop(dialog,draft),child:const Text('تطبيق خصائص العنصر')),
      ]);
    }));
    if(result==null||!context.mounted)return;
    try{c.setStyle(id,result);}catch(e){ScaffoldMessenger.of(context).showSnackBar(SnackBar(content:Text('$e')));}
  }
  @override Widget build(BuildContext context){
    final c=NativeElementScope.of(context);
    if(c==null)return child;
    final style=c.style(id),accent=_color(style['foreground']),border=_color(style['border']),background=_color(style['background']);
    final base=Theme.of(context);
    final font=(style['font'] as num?)?.toDouble();
    final radius=(style['radius'] as num?)?.toDouble()??18;
    if(style.isEmpty&&!c.editing&&(!c.editable||!longPress))return child;
    final shape=style.containsKey('radius')||border!=null
      ?RoundedRectangleBorder(borderRadius:BorderRadius.circular(radius),side:border==null?BorderSide.none:BorderSide(color:border)):null;
    final inputBorder=shape==null?null:OutlineInputBorder(borderRadius:BorderRadius.circular(radius),borderSide:BorderSide(color:border??base.colorScheme.outline));
    final filledColor=background??accent;
    final onFilled=filledColor==null?null:(ThemeData.estimateBrightnessForColor(filledColor)==Brightness.dark?Colors.white:Colors.black);
    WidgetStateProperty<T?>? enabledValue<T>(T? v)=>v==null?null:WidgetStateProperty.resolveWith<T?>((states)=>states.contains(WidgetState.disabled)?null:v);
    ButtonStyle buttonStyle(ButtonStyle? original,{bool filled=false})=>(original??const ButtonStyle()).merge(ButtonStyle(
      backgroundColor:filled?enabledValue(filledColor):null,
      foregroundColor:enabledValue(filled?onFilled:accent),
      shape:shape==null?null:WidgetStatePropertyAll<OutlinedBorder>(shape),
      side:border==null?null:WidgetStatePropertyAll(BorderSide(color:border)),
    ));
    final theme=style.isEmpty?base:base.copyWith(
      colorScheme:accent==null?base.colorScheme:base.colorScheme.copyWith(primary:accent),
      iconTheme:base.iconTheme.copyWith(color:accent),
      cardTheme:base.cardTheme.copyWith(color:background,shape:shape),
      listTileTheme:base.listTileTheme.copyWith(tileColor:background,shape:shape,iconColor:accent),
      inputDecorationTheme:base.inputDecorationTheme.copyWith(filled:background==null?null:true,fillColor:background,border:inputBorder,enabledBorder:inputBorder,focusedBorder:inputBorder),
      filledButtonTheme:FilledButtonThemeData(style:buttonStyle(base.filledButtonTheme.style,filled:true)),
      elevatedButtonTheme:ElevatedButtonThemeData(style:buttonStyle(base.elevatedButtonTheme.style,filled:true)),
      outlinedButtonTheme:OutlinedButtonThemeData(style:buttonStyle(base.outlinedButtonTheme.style)),
      textButtonTheme:TextButtonThemeData(style:buttonStyle(base.textButtonTheme.style)),
    );
    final media=MediaQuery.of(context);
    final decorated=Theme(data:theme,child:MediaQuery(data:font==null?media:media.copyWith(textScaler:TextScaler.linear(media.textScaler.scale(14)/14*font/14)),child:child));
    return Stack(fit:StackFit.passthrough,children:[
      GestureDetector(behavior:HitTestBehavior.deferToChild,onLongPress:c.editable&&longPress&&!c.editing?()=>_edit(context,c):null,child:decorated),
      if(border!=null||c.editing||style.containsKey('radius'))
        Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:BoxDecoration(borderRadius:BorderRadius.circular(radius),border:Border.all(color:border??(c.editing?base.colorScheme.primary:base.colorScheme.outlineVariant),width:c.editing?2:1.5))))),
      if(c.editing)Positioned.fill(child:Semantics(button:true,label:'تحرير $title',child:GestureDetector(key:ValueKey('native-edit-$id'),behavior:HitTestBehavior.opaque,onTap:()=>_edit(context,c),onLongPress:()=>_edit(context,c)))),
    ]);
  }
}
