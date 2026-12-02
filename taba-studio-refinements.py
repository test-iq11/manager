from pathlib import Path
root=Path.cwd()
def replace(s,a,b):
    assert s.count(a)==1, ('Expected unique fragment',a[:160],s.count(a))
    return s.replace(a,b)
def write(path,s):
    (root/path).write_text(s)
    print('Refined',path)
s=(root/'lib/model.dart').read_text()
s=replace(s,'class EditSpec {','''const identityCurves=<double>[0,.25,.5,.75,1,0,.25,.5,.75,1,0,.25,.5,.75,1,0,.25,.5,.75,1];
class RegionEdit {
  final String operation,shape;
  final List<double> points;
  final double radius,strength;
  const RegionEdit({required this.operation,required this.shape,required this.points,this.radius=.03,this.strength=1});
  bool get valid=>const ['blackout','clean','lighten','darken','contrast'].contains(operation)&&const ['rect','brush'].contains(shape)&&points.length>=2&&points.length<=256&&points.length.isEven&&(shape!='rect'||points.length==4)&&points.every((p)=>p.isFinite&&p>=0&&p<=1)&&radius.isFinite&&radius>=.005&&radius<=.12&&strength.isFinite&&strength>=0&&strength<=1;
  Map<String,dynamic> toJson()=>{'operation':operation,'shape':shape,'points':points,'radius':radius,'strength':strength};
  factory RegionEdit.fromJson(Map<String,dynamic> j){
    final r=RegionEdit(operation:j['operation'] as String,shape:j['shape'] as String,points:(j['points'] as List).map((v)=>(v as num).toDouble()).toList(),radius:(j['radius'] as num).toDouble(),strength:(j['strength'] as num).toDouble());
    if(!r.valid)throw const FormatException('Invalid local mask');return r;
  }
}
List<RegionEdit> _readRegions(dynamic value){
  if(value==null)return const [];
  if(value is! List||value.length>24)throw const FormatException('Too many local masks');
  return value.map((v)=>RegionEdit.fromJson(Map<String,dynamic>.from(v as Map))).toList();
}
List<double> _readCurves(dynamic value){
  if(value==null)return identityCurves;
  if(value is! List||value.length!=20||value.any((v)=>v is! num||!v.isFinite||v<0||v>1))throw const FormatException('Invalid curves');
  return value.map((v)=>(v as num).toDouble()).toList();
}
class EditSpec {''')
s=replace(s,'final double exposure, saturation, warmth, highlights, shadows, gamma, curvature;','final double exposure, saturation, warmth, highlights, shadows, gamma, curvature,tint,ink,cleanup,shadowStrength;\n  final List<double> curves;\n  final List<RegionEdit> regions;')
s=replace(s,'this.curvature=0,this.gray=false','this.curvature=0,this.tint=0,this.ink=0,this.cleanup=0,this.shadowStrength=1,this.curves=identityCurves,this.regions=const [],this.gray=false')
s=replace(s,'double? curvature,bool? gray','double? curvature,double? tint,double? ink,double? cleanup,double? shadowStrength,List<double>? curves,List<RegionEdit>? regions,bool? gray')
s=replace(s,'curvature:curvature??this.curvature,gray:','curvature:curvature??this.curvature,tint:tint??this.tint,ink:ink??this.ink,cleanup:cleanup??this.cleanup,shadowStrength:shadowStrength??this.shadowStrength,curves:curves??this.curves,regions:regions??this.regions,gray:')
s=replace(s,"'curvature':curvature,'gray':gray","'curvature':curvature,'tint':tint,'ink':ink,'cleanup':cleanup,'shadowStrength':shadowStrength,'curves':curves,'regions':regions.map((r)=>r.toJson()).toList(),'gray':gray")
s=replace(s,"curvature:_setting(j,'curvature',0,-1,1),gray:","curvature:_setting(j,'curvature',0,-1,1),tint:_setting(j,'tint',0,-1,1),ink:_setting(j,'ink',0,0,1),cleanup:_setting(j,'cleanup',0,0,1),shadowStrength:_setting(j,'shadowStrength',1,0,1),curves:_readCurves(j['curves']),regions:_readRegions(j['regions']),gray:")
s=replace(s,'gamma:other.gamma);','gamma:other.gamma,tint:other.tint,ink:other.ink,cleanup:other.cleanup,shadowStrength:other.shadowStrength,curves:List.of(other.curves));')
s=replace(s,'bool get advancedIdentity=>exposure==0&&saturation==1&&warmth==0&&highlights==0&&shadows==0&&gamma==1&&curvature==0;','bool get toneIdentity=>exposure==0&&saturation==1&&warmth==0&&highlights==0&&shadows==0&&gamma==1&&curvature==0&&tint==0&&ink==0&&cleanup==0&&curves.length==20&&List.generate(20,(i)=>curves[i]==identityCurves[i]).every((v)=>v);\n  bool get advancedIdentity=>toneIdentity&&shadowStrength==1&&regions.isEmpty;')
write('lib/model.dart',s)
s=(root/'lib/engine.dart').read_text()
s=replace(s,'if(!e.advancedIdentity)out=applyAdvancedImage(out,e);','if(!e.toneIdentity)out=applyAdvancedImage(out,e);')
s=replace(s,'final correction=bg==null?1.0:(235/math.max(95,bg.getPixel((x*(bg.width-1)/(w-1)).round(),(y*(bg.height-1)/(h-1)).round()).luminance)).clamp(.8,2.2);','final correction=bg==null?1.0:1+( (235/math.max(95,bg.getPixel((x*(bg.width-1)/(w-1)).round(),(y*(bg.height-1)/(h-1)).round()).luminance)).clamp(.8,2.2)-1)*e.shadowStrength;')
s=replace(s,'  return im.encodeJpg(out,quality:95);\n}\n\nclass PrintRequest','  if(e.regions.isNotEmpty)applyRegions(out,e.regions);\n  return im.encodeJpg(out,quality:95);\n}\n\nclass PrintRequest')
s=replace(s,'final warmth=e.warmth.clamp(-1.0,1.0).toDouble()*32;','''final warmth=e.warmth.clamp(-1.0,1.0).toDouble()*32;
  final tint=e.tint.clamp(-1.0,1.0).toDouble()*24;
  double curve(double v,int channel){
    final x=(v/255).clamp(0.0,1.0)*4,lo=math.min(3,x.floor()),f=x-lo,offset=channel*5;
    return 255*(e.curves[offset+lo]*(1-f)+e.curves[offset+lo+1]*f);
  }
  final rgb=List.generate(3,(c)=>List<double>.generate(256,(i)=>curve(i.toDouble(),c+1)));
  double finish(double v,int channel){
    var n=v.clamp(0.0,255.0).toDouble();
    n+=n<128?-e.ink*.45*n:e.ink*.35*(255-n);
    if(n>165)n+=(255-n)*e.cleanup*((n-165)/90);
    return rgb[channel][n.round().clamp(0,255)];
  }''')
s=replace(s,'return 255*math.pow(v,1/gamma).toDouble();','return curve(255*math.pow(v,1/gamma).toDouble(),0);')
s=replace(s,'out.setPixelRgb(x,y,(lum+(r-lum)*sat+warmth).clamp(0,255),(lum+(g-lum)*sat).clamp(0,255),(lum+(bl-lum)*sat-warmth).clamp(0,255));','out.setPixelRgb(x,y,finish(lum+(r-lum)*sat+warmth-tint*.5,0),finish(lum+(g-lum)*sat+tint,1),finish(lum+(bl-lum)*sat-warmth-tint*.5,2));')
s+='''
// The redaction operation writes solid black pixels in the exported raster.
void applyRegions(im.Image image,List<RegionEdit> regions){
  final w=image.width,h=image.height;
  for(final region in regions){
    if(!region.valid)throw const FormatException('Invalid mask');
    void change(int x,int y,double weight){
      if(weight<=0)return;
      final p=image.getPixel(x,y),a=region.operation=='blackout'?1.0:region.strength*weight;
      double channel(num v){
        final result=switch(region.operation){
          'blackout'=>0.0,'clean'=>v+(255-v)*a,'lighten'=>v+(255-v)*a*.65,'darken'=>v*(1-.65*a),'contrast'=>(v-128)*(1+a*.8)+128,_=>v.toDouble()
        };
        return result.clamp(0.0,255.0).toDouble();
      }
      image.setPixelRgb(x,y,channel(p.r),channel(p.g),channel(p.b));
    }
    if(region.shape=='rect'){
      final p=region.points;
      final x0=(math.min(p[0],p[2])*(w-1)).floor(),x1=(math.max(p[0],p[2])*(w-1)).ceil(),y0=(math.min(p[1],p[3])*(h-1)).floor(),y1=(math.max(p[1],p[3])*(h-1)).ceil();
      for(var y=y0;y<=y1;y++){for(var x=x0;x<=x1;x++){change(x,y,1);}}
      continue;
    }
    final xs=<double>[for(var i=0;i<region.points.length;i+=2)region.points[i]*(w-1)],ys=<double>[for(var i=1;i<region.points.length;i+=2)region.points[i]*(h-1)];
    final radius=math.max(1.0,region.radius*math.min(w,h));
    final left=math.max(0,(xs.reduce(math.min)-radius).floor()),right=math.min(w-1,(xs.reduce(math.max)+radius).ceil()),top=math.max(0,(ys.reduce(math.min)-radius).floor()),bottom=math.min(h-1,(ys.reduce(math.max)+radius).ceil());
    final mw=right-left+1,mask=Uint8List(mw*(bottom-top+1));
    for(var i=0;i<math.max(1,xs.length-1);i++){
      final j=math.min(i+1,xs.length-1),ax=xs[i],ay=ys[i],bx=xs[j],by=ys[j],dx=bx-ax,dy=by-ay,den=dx*dx+dy*dy;
      final x0=math.max(left,(math.min(ax,bx)-radius).floor()),x1=math.min(right,(math.max(ax,bx)+radius).ceil()),y0=math.max(top,(math.min(ay,by)-radius).floor()),y1=math.min(bottom,(math.max(ay,by)+radius).ceil());
      for(var y=y0;y<=y1;y++){for(var x=x0;x<=x1;x++){
        final t=den==0?0.0:((x-ax)*dx+(y-ay)*dy)/den,u=t.clamp(0.0,1.0);
        final ddx=x-ax-u*dx,ddy=y-ay-u*dy,dist2=ddx*ddx+ddy*ddy;if(dist2>radius*radius)continue;
        final strength=region.operation=='blackout'?255:((1-math.sqrt(dist2)/radius)*380).clamp(0,255).round(),index=(y-top)*mw+x-left;
        if(strength>mask[index])mask[index]=strength;
      }}
    }
    for(var y=top;y<=bottom;y++){for(var x=left;x<=right;x++){change(x,y,mask[(y-top)*mw+x-left]/255);}}
  }
}
List<List<int>> imageHistogram(Uint8List bytes){
  final raw=decode(bytes),s=im.copyResize(raw,width:math.min(320,raw.width));
  final hist=List.generate(3,(_)=>List<int>.filled(64,0));
  for(var y=0;y<s.height;y++){for(var x=0;x<s.width;x++){
    final p=s.getPixel(x,y);hist[0][p.r.toInt().clamp(0,255)~/4]++;hist[1][p.g.toInt().clamp(0,255)~/4]++;hist[2][p.b.toInt().clamp(0,255)~/4]++;
  }}return hist;
}
EditSpec suggestEnhancement(ProcessRequest request){
  final raw=decode(request.bytes),s=im.copyResize(raw,width:math.min(raw.width,240));
  final lum=<double>[];double r=0,g=0,b=0;var n=0;
  for(var y=0;y<s.height;y++){for(var x=0;x<s.width;x++){
    final p=s.getPixel(x,y),l=p.luminance.toDouble();lum.add(l);if(l>175){r+=p.r;g+=p.g;b+=p.b;n++;}
  }}lum.sort();
  final lo=lum[(lum.length*.05).floor()],hi=lum[(lum.length*.95).floor()];
  return request.edit.copy(brightness:(230/math.max(160,hi)).clamp(.8,1.4).toDouble(),contrast:(180/math.max(100,hi-lo)).clamp(1.0,1.45).toDouble(),warmth:n==0?0:((b-r)/n/64).clamp(-.45,.45).toDouble(),tint:n==0?0:(((r+b)/2-g)/n/40).clamp(-.45,.45).toDouble(),sharpness:.16);
}
'''
write('lib/engine.dart',s)
write('lib/local_tools.dart','''import 'dart:math' as math;
import 'dart:ui' as ui;
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'model.dart';
import 'engine.dart';
import 'live_preview.dart';

const localNames={'blackout':'إخفاء بالأسود','clean':'تنظيف موضعي','lighten':'تفتيح موضعي','darken':'تعتيم موضعي','contrast':'تباين موضعي'};
class LocalEditor extends StatefulWidget{
  final Uint8List bytes;
  final List<RegionEdit> initial;
  const LocalEditor({super.key,required this.bytes,required this.initial});
  @override State<LocalEditor> createState()=>_LocalEditorState();
}
class _LocalEditorState extends State<LocalEditor>{
  late final regions=List<RegionEdit>.of(widget.initial);
  ui.Image? image;String? error;
  String op='blackout',shape='rect';
  double radius=.03,strength=1;
  List<double> points=[];
  @override void initState(){super.initState();load();}
  Future<void> load()async{
    try{final codec=await ui.instantiateImageCodec(widget.bytes);try{final frame=await codec.getNextFrame();if(!mounted){frame.image.dispose();return;}setState(()=>image=frame.image);}finally{codec.dispose();}}
    catch(e){if(mounted)setState(()=>error=e.toString());}
  }
  @override void dispose(){image?.dispose();super.dispose();}
  List<double> xy(Offset p,Size s)=>[(p.dx/s.width).clamp(0.0,1.0),(p.dy/s.height).clamp(0.0,1.0)];
  void start(Offset p,Size s){if(regions.length>=24)return;setState(()=>points=xy(p,s));}
  void move(Offset p,Size s){
    if(points.isEmpty)return;final q=xy(p,s);
    setState((){if(shape=='rect'){points=[points[0],points[1],...q];}else if(points.length<256&&((q[0]-points[points.length-2]).abs()+(q[1]-points.last).abs()>.003)){points.addAll(q);}});
  }
  void end(){
    final r=RegionEdit(operation:op,shape:shape,points:List.of(points),radius:radius,strength:op=='blackout'?1:strength);
    setState((){if(r.valid&&regions.length<24)regions.add(r);points=[];});
  }
  @override Widget build(BuildContext context){
    final current=image;
    return Scaffold(appBar:AppBar(title:const Text('فرشاة وأقنعة موضعية'),actions:[IconButton(tooltip:'تراجع عن القناع الأخير',onPressed:regions.isEmpty?null:()=>setState(()=>regions.removeLast()),icon:const Icon(Icons.undo)),IconButton(tooltip:'مسح الأقنعة',onPressed:regions.isEmpty?null:()=>setState(()=>regions.clear()),icon:const Icon(Icons.delete_sweep_outlined))]),body:SafeArea(child:Column(children:[
      Expanded(child:ColoredBox(color:Theme.of(context).colorScheme.surfaceContainerHighest,child:Center(child:current==null?Text(error??'تحميل الصورة…'):LayoutBuilder(builder:(ctx,b){
        final scale=math.min(b.maxWidth/current.width,b.maxHeight/current.height),s=Size(current.width*scale,current.height*scale);
        final pending=RegionEdit(operation:op,shape:shape,points:points,radius:radius,strength:strength);
        return SizedBox(width:s.width,height:s.height,child:GestureDetector(behavior:HitTestBehavior.opaque,onPanStart:(d)=>start(d.localPosition,s),onPanUpdate:(d)=>move(d.localPosition,s),onPanEnd:(_)=>end(),onPanCancel:()=>setState(()=>points=[]),child:CustomPaint(foregroundPainter:_RegionPainter([...regions,if(pending.valid)pending]),child:RawImage(image:current,fit:BoxFit.fill))));
      })))),
      Flexible(child:ListView(padding:const EdgeInsets.all(12),children:[
        const Text('اسحب فوق الصورة. الإخفاء الأسود يُدمج في الصورة الناتجة؛ الأصل غير المحجوب يبقى في المشروع والنسخ الاحتياطية.'),
        DropdownButtonFormField<String>(initialValue:op,decoration:const InputDecoration(labelText:'الأداة'),items:localNames.entries.map((e)=>DropdownMenuItem(value:e.key,child:Text(e.value))).toList(),onChanged:(v)=>setState(()=>op=v!)),
        const SizedBox(height:8),SegmentedButton<String>(segments:const [ButtonSegment(value:'rect',label:Text('مستطيل')),ButtonSegment(value:'brush',label:Text('فرشاة'))],selected:{shape},onSelectionChanged:(v)=>setState(()=>shape=v.first)),
        if(shape=='brush')... [const Text('حجم الفرشاة'),Slider(value:radius,min:.005,max:.12,onChanged:(v)=>setState(()=>radius=v))],
        if(op!='blackout')...[const Text('قوة التأثير'),Slider(value:strength,min:0,max:1,onChanged:(v)=>setState(()=>strength=v))],
        Text('الأقنعة: '+regions.length.toString()+' / 24'),
        for(var i=0;i<regions.length;i++)ListTile(dense:true,title:Text(localNames[regions[i].operation]??''),trailing:IconButton(tooltip:'حذف القناع',onPressed:()=>setState(()=>regions.removeAt(i)),icon:const Icon(Icons.close))),
      ])),
      Padding(padding:const EdgeInsets.all(12),child:FilledButton.icon(onPressed:current==null?null:()=>Navigator.pop(context,regions),icon:const Icon(Icons.check),label:const Text('اعتماد الأقنعة')))
    ])));
  }
}
class _RegionPainter extends CustomPainter{
  final List<RegionEdit> regions;const _RegionPainter(this.regions);
  @override void paint(Canvas c,Size s){
    for(final r in regions){
      final color=switch(r.operation){'blackout'=>Colors.black,'clean'=>Colors.white70,'darken'=>Colors.blueGrey.withValues(alpha:.5),'lighten'=>Colors.yellow.withValues(alpha:.5),_=>Colors.green.withValues(alpha:.45)};
      final p=Paint()..color=color..strokeCap=StrokeCap.round..strokeJoin=StrokeJoin.round;
      Offset point(int i)=>Offset(r.points[i*2]*s.width,r.points[i*2+1]*s.height);
      if(r.shape=='rect'){c.drawRect(Rect.fromPoints(point(0),point(1)),p);}
      else{p.strokeWidth=r.radius*math.min(s.width,s.height)*2;p.style=PaintingStyle.stroke;final path=Path()..moveTo(point(0).dx,point(0).dy);
        for(var i=1;i<r.points.length~/2;i++){final v=point(i);path.lineTo(v.dx,v.dy);}
        if(r.points.length==2){p.style=PaintingStyle.fill;c.drawCircle(point(0),p.strokeWidth/2,p);}else{c.drawPath(path,p);}
      }
    }
  }
  @override bool shouldRepaint(covariant _RegionPainter old)=>true;
}
class CurveControls extends StatefulWidget{
  final List<double> curves;
  final ValueChanged<List<double>>? onChanged;
  const CurveControls({super.key,required this.curves,this.onChanged});
  @override State<CurveControls> createState()=>_CurveControlsState();
}
class _CurveControlsState extends State<CurveControls>{
  int channel=0,point=2;
  void update(double v){final c=List<double>.of(widget.curves);c[channel*5+point]=v.clamp(0.0,1.0);widget.onChanged?.call(c);}
  void drag(Offset p,Size s,{bool choose=false}){if(widget.onChanged==null)return;if(choose)setState(()=>point=(p.dx/s.width*4).round().clamp(0,4));update(1-p.dy/s.height);}
  @override Widget build(BuildContext context)=>Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    DropdownButtonFormField<int>(initialValue:channel,decoration:const InputDecoration(labelText:'منحنى الألوان'),items:const [DropdownMenuItem(value:0,child:Text('عام')),DropdownMenuItem(value:1,child:Text('أحمر')),DropdownMenuItem(value:2,child:Text('أخضر')),DropdownMenuItem(value:3,child:Text('أزرق'))],onChanged:(v)=>setState(()=>channel=v!)),
    const SizedBox(height:8),SizedBox(height:170,child:LayoutBuilder(builder:(ctx,b){final size=Size(b.maxWidth,b.maxHeight);return GestureDetector(behavior:HitTestBehavior.opaque,onTapDown:(d)=>drag(d.localPosition,size,choose:true),onPanStart:(d)=>drag(d.localPosition,size,choose:true),onPanUpdate:(d)=>drag(d.localPosition,size),child:CustomPaint(size:size,painter:_CurvePainter(widget.curves.sublist(channel*5,channel*5+5),point,[Theme.of(context).colorScheme.primary,Colors.redAccent,Colors.green,Colors.blueAccent][channel],Theme.of(context).colorScheme.outlineVariant)));})),
    Slider(value:widget.curves[channel*5+point],min:0,max:1,onChanged:widget.onChanged==null?null:update),
    TextButton(onPressed:widget.onChanged==null?null:()=>widget.onChanged!(List.of(identityCurves)),child:const Text('إعادة المنحنيات'))
  ]);
}
class _CurvePainter extends CustomPainter{
  final List<double> values;final int point;final Color color,grid;
  const _CurvePainter(this.values,this.point,this.color,this.grid);
  @override void paint(Canvas c,Size s){
    final pen=Paint()..color=grid..strokeWidth=1;
    for(var i=0;i<=4;i++){c.drawLine(Offset(s.width*i/4,0),Offset(s.width*i/4,s.height),pen);c.drawLine(Offset(0,s.height*i/4),Offset(s.width,s.height*i/4),pen);}
    c.drawLine(Offset(0,s.height),Offset(s.width,0),pen);
    final path=Path();
    for(var i=0;i<5;i++){final p=Offset(i*s.width/4,(1-values[i])*s.height);if(i==0){path.moveTo(p.dx,p.dy);}else{path.lineTo(p.dx,p.dy);}}
    c.drawPath(path,Paint()..color=color..strokeWidth=2.5..style=PaintingStyle.stroke);
    for(var i=0;i<5;i++){c.drawCircle(Offset(i*s.width/4,(1-values[i])*s.height),i==point?6:4,Paint()..color=color);}
  }
  @override bool shouldRepaint(covariant _CurvePainter old)=>true;
}
class HistogramView extends StatefulWidget{
  final Uint8List bytes;const HistogramView({super.key,required this.bytes});
  @override State<HistogramView> createState()=>_HistogramViewState();
}
class _HistogramViewState extends State<HistogramView>{
  List<List<int>>? hist;
  late final LivePreviewQueue<Uint8List,List<List<int>>> queue=LivePreviewQueue(process:(b)=>compute(imageHistogram,b),onResult:(h){if(mounted)setState(()=>hist=h);},onError:(_){},onActivity:(_){});
  @override void initState(){super.initState();queue.submit(widget.bytes);}
  @override void didUpdateWidget(covariant HistogramView old){super.didUpdateWidget(old);if(!identical(old.bytes,widget.bytes))queue.submit(widget.bytes);}
  @override void dispose(){queue.close();super.dispose();}
  @override Widget build(BuildContext context)=>SizedBox(height:110,width:double.infinity,child:hist==null?const Center(child:CircularProgressIndicator()):CustomPaint(painter:_HistogramPainter(hist!)));
}
class _HistogramPainter extends CustomPainter{
  final List<List<int>> hist;const _HistogramPainter(this.hist);
  @override void paint(Canvas c,Size s){
    final max=math.max(1,hist.expand((a)=>a).reduce(math.max));
    final colors=[Colors.redAccent,Colors.green,Colors.blueAccent];
    for(var ch=0;ch<3;ch++){
      final path=Path()..moveTo(0,s.height);
      for(var i=0;i<hist[ch].length;i++){path.lineTo(s.width*i/(hist[ch].length-1),s.height*(1-math.sqrt(hist[ch][i]/max)));}
      path.lineTo(s.width,s.height);path.close();c.drawPath(path,Paint()..color=colors[ch].withValues(alpha:.35));
    }
  }
  @override bool shouldRepaint(covariant _HistogramPainter old)=>old.hist!=hist;
}
''')
s=(root/'lib/editor.dart').read_text()
s=replace(s,"import 'live_preview.dart';","import 'live_preview.dart';\nimport 'local_tools.dart';")
s=replace(s,'  bool compareOriginal=false;','  bool compareOriginal=false,showHistogram=false;')
s=replace(s,'  Future<void> autoCurvature()async{','''  Future<void> editRegions()async{
    if(thumb==null||busy)return;setState(()=>busy=true);
    try{
      final data=await compute(processImage,ProcessRequest(thumb!,spec.copy(regions:[])));
      if(!mounted)return;
      final regions=await Navigator.push<List<RegionEdit>>(context,MaterialPageRoute(builder:(_)=>LocalEditor(bytes:data,initial:spec.regions)));
      if(!mounted||regions==null)return;
      setState(()=>busy=false);changeSpec(()=>spec=spec.copy(regions:regions));
    }catch(e){if(mounted)setState(()=>previewError=e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
  }
  Future<void> autoEnhance()async{
    if(thumb==null||busy)return;setState(()=>busy=true);
    try{final value=await compute(suggestEnhancement,ProcessRequest(thumb!,spec));if(!mounted)return;setState(()=>busy=false);changeSpec(()=>spec=value);}
    catch(e){if(mounted)setState(()=>previewError=e.toString());}
    finally{if(mounted)setState(()=>busy=false);}
  }
  Future<void> autoCurvature()async{''')
s=replace(s,"slider('حرارة الألوان',spec.warmth,-1,1,(v)=>spec=spec.copy(warmth:v))","""slider('حرارة الألوان',spec.warmth,-1,1,(v)=>spec=spec.copy(warmth:v)),
      slider('توازن الأخضر والأرجواني',spec.tint,-1,1,(v)=>spec=spec.copy(tint:v)),
      slider('تعزيز الحبر',spec.ink,0,1,(v)=>spec=spec.copy(ink:v)),
      slider('تنظيف الخلفية',spec.cleanup,0,1,(v)=>spec=spec.copy(cleanup:v)),
      slider('قوة إزالة الظلال',spec.shadowStrength,0,1,(v)=>spec=spec.copy(shadowStrength:v,shadow:true)),
      OutlinedButton.icon(onPressed:busy||thumb==null?null:autoEnhance,icon:const Icon(Icons.auto_awesome),label:const Text('اقتراح تحسين تلقائي')),
      CurveControls(curves:spec.curves,onChanged:busy||(showPreview&&!widget.adjustOnly)?null:(v)=>changeSpec(()=>spec=spec.copy(curves:v))),
      SwitchListTile(title:const Text('المدرج اللوني RGB'),value:showHistogram,onChanged:(v)=>setState(()=>showHistogram=v)),
      if(showHistogram&&(preview??thumb)!=null)HistogramView(bytes:(preview??thumb)!)""")
s=replace(s,"Text('تصحيح انحناء الصفحة',style:Theme.of(context).textTheme.titleMedium),","""Text('تصحيح انحناء الصفحة',style:Theme.of(context).textTheme.titleMedium),
      OutlinedButton.icon(onPressed:busy||thumb==null?null:editRegions,icon:const Icon(Icons.brush_outlined),label:Text('أقنعة وفرشاة · '+spec.regions.length.toString())),""")
# Prevent an unnoticed crop/rotation change from invalidating earlier privacy masks.
s=replace(s,'    final chosen=spec;\n    setState','''    if(finish&&spec.regions.any((r)=>r.operation=='blackout')&&(!listEquals(widget.initial.quad,spec.quad)||widget.initial.angle!=spec.angle||widget.initial.curvature!=spec.curvature)){
      final accepted=await showDialog<bool>(context:context,builder:(ctx)=>AlertDialog(title:const Text('راجع مواضع الإخفاء'),content:const Text('تغيّرت هندسة الصورة. تأكد أن الأقنعة تغطي البيانات المطلوبة في النتيجة النهائية.'),actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('مراجعة')),FilledButton(onPressed:()=>Navigator.pop(ctx,true),child:const Text('متابعة'))]));
      if(accepted!=true||!mounted)return;
    }
    final chosen=spec;
    setState''')
write('lib/editor.dart',s)
write('test/studio_local_test.dart','''import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as im;
import 'package:taba/model.dart';
import 'package:taba/engine.dart';
void main(){
  test('Blackout writes black pixels and does not affect the rest of the raster',(){
    final src=im.Image(width:100,height:100,numChannels:3);im.fill(src,color:im.ColorRgb8(230,230,230));
    const mask=RegionEdit(operation:'blackout',shape:'rect',points:[.2,.2,.6,.6]);
    applyRegions(src,[mask]);expect(src.getPixel(35,35).r,0);expect(src.getPixel(5,5).r,230);
    final spec=const EditSpec(regions:[mask]);expect(isIdentityEdit(spec),isFalse);expect(EditSpec.fromJson(spec.toJson()).regions.first.toJson(),mask.toJson());
  });
  test('Curve settings persist and change real pixel values',(){
    final src=im.Image(width:8,height:8,numChannels:3);im.fill(src,color:im.ColorRgb8(128,128,128));
    final curves=List<double>.of(identityCurves)..[2]=.75;
    final e=EditSpec(curves:curves);final out=applyAdvancedImage(src,e);
    expect(out.getPixel(1,1).r,greaterThan(170));expect(EditSpec.fromJson(e.toJson()).curves,curves);
  });
}
''')
