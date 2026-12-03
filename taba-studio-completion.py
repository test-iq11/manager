from pathlib import Path
root=Path.cwd()
def replace(s,a,b):
    assert s.count(a)==1, ('Expected unique fragment',a[:160],s.count(a))
    return s.replace(a,b)
def write(path,s):
    (root/path).write_text(s)
    print('Completed extension',path)
# PDFBox native integration: original PDF page operations and AES-256 password protection.
s=(root/'tool/bootstrap_android.sh').read_text()
s=replace(s,'gradle.write_text(g)','''if 'com.tom-roush:pdfbox-android' not in g:
    g += '\\n\\ndependencies {\\n    implementation("com.tom-roush:pdfbox-android:2.0.27.0")\\n}\\n'
# PDFBox treats JP2ForAndroid as optional; only page assembly/encryption use PDFBox.
# Preserve R8 for the rest of the app and suppress exactly these optional references.
rules=Path('android/app/taba-pdfbox-optional.pro')
rules.write_text('# Optional JPX codec is not bundled; native PDF operations preserve encoded image streams.\\n-dontwarn com.gemalto.jp2.JP2Decoder\\n-dontwarn com.gemalto.jp2.JP2Encoder\\n')
g += '\\nandroid {\\n    buildTypes {\\n        getByName("release") {\\n            proguardFiles(file("taba-pdfbox-optional.pro"))\\n        }\\n    }\\n}\\n'
gradle.write_text(g)''')
write('tool/bootstrap_android.sh',s)
s=(root/'tool/android_overlay/MainActivity.kt').read_text()
s=replace(s,'import java.util.concurrent.Executors','''import java.util.concurrent.Executors
import java.util.UUID
import com.tom_roush.pdfbox.android.PDFBoxResourceLoader
import com.tom_roush.pdfbox.io.MemoryUsageSetting
import com.tom_roush.pdfbox.pdmodel.PDDocument
import com.tom_roush.pdfbox.pdmodel.encryption.AccessPermission
import com.tom_roush.pdfbox.pdmodel.encryption.InvalidPasswordException
import com.tom_roush.pdfbox.pdmodel.encryption.StandardProtectionPolicy
import io.flutter.plugin.common.MethodCall''')
s=replace(s,'        super.configureFlutterEngine(flutterEngine)','        super.configureFlutterEngine(flutterEngine)\n        PDFBoxResourceLoader.init(applicationContext)')
s=replace(s,'            if (call.method != "clipboardImage")','            if (call.method in setOf("pdfCount", "pdfTransform", "pdfProtect")) { handlePdf(call, result); return@setMethodCallHandler }\n            if (call.method != "clipboardImage")')
s=replace(s,'    override fun onPostResume() {','''    private fun pdfMemory(): MemoryUsageSetting = MemoryUsageSetting.setupMixed(32L * 1024 * 1024).setTempDir(cacheDir)

    private fun openPdf(bytes: ByteArray, password: String): PDDocument {
        require(bytes.isNotEmpty() && bytes.size <= maxBytes) { "PDF too large" }
        return PDDocument.load(bytes, password, null, null, pdfMemory())
    }

    private fun protectPdf(document: PDDocument, password: String) {
        require(password.length in 8..100) { "Password length must be 8–100" }
        val policy = StandardProtectionPolicy(UUID.randomUUID().toString(), password, AccessPermission())
        policy.setEncryptionKeyLength(256)
        policy.setPreferAES(true)
        document.protect(policy)
    }

    private fun savePdf(document: PDDocument): ByteArray {
        val out = ByteArrayOutputStream()
        document.save(out)
        require(out.size() <= 96 * 1024 * 1024) { "PDF output too large" }
        return out.toByteArray()
    }

    private fun handlePdf(call: MethodCall, result: MethodChannel.Result) {
        executor.execute {
            try {
                val response: Any = when (call.method) {
                    "pdfCount" -> {
                        val bytes = call.argument<ByteArray>("bytes") ?: error("Missing PDF")
                        val password = call.argument<String>("password") ?: ""
                        openPdf(bytes, password).use { doc ->
                            require(doc.numberOfPages in 1..1000) { "Unsupported page count" }
                            mapOf("count" to doc.numberOfPages, "encrypted" to doc.isEncrypted)
                        }
                    }
                    "pdfProtect" -> {
                        val bytes = call.argument<ByteArray>("bytes") ?: error("Missing PDF")
                        val password = call.argument<String>("password") ?: error("Missing password")
                        openPdf(bytes, "").use { doc ->
                            protectPdf(doc, password)
                            savePdf(doc)
                        }
                    }
                    "pdfTransform" -> {
                        val inputs = call.argument<List<Map<String, Any?>>>("documents") ?: error("Missing documents")
                        val order = call.argument<List<Map<String, Any?>>>("pages") ?: error("Missing page order")
                        require(inputs.size in 1..20 && order.size in 1..500)
                        require(inputs.sumOf { (it["bytes"] as? ByteArray)?.size?.toLong() ?: 0L } <= 64L * 1024 * 1024)
                        val sources = mutableListOf<PDDocument>()
                        try {
                            for (input in inputs) {
                                val bytes = input["bytes"] as? ByteArray ?: error("Missing PDF")
                                val doc = openPdf(bytes, input["password"] as? String ?: "")
                                sources.add(doc)
                                val permission = doc.currentAccessPermission
                                require(permission.canAssembleDocument() && permission.canExtractContent()) { "The PDF does not permit page assembly or extraction" }
                            }
                            PDDocument(pdfMemory()).use { output ->
                                for (item in order) {
                                    val source = sources[(item["document"] as Number).toInt()]
                                    val index = (item["page"] as Number).toInt()
                                    val turns = (item["turns"] as Number).toInt()
                                    require(index in 0 until source.numberOfPages && turns in 0..3)
                                    val original = source.getPage(index)
                                    val page = output.importPage(original)
                                    // Copy inherited page resources before the source document closes.
                                    if (original.resources != null) page.resources = original.resources
                                    page.rotation = ((original.rotation + turns * 90) % 360 + 360) % 360
                                }
                                val password = call.argument<String>("protect")
                                if (!password.isNullOrEmpty()) protectPdf(output, password)
                                savePdf(output)
                            }
                        } finally { for (source in sources) { try { source.close() } catch (_: Exception) {} } }
                    }
                    else -> error("Unknown PDF operation")
                }
                runOnUiThread { result.success(response) }
            } catch (_: InvalidPasswordException) {
                runOnUiThread { result.error("PDF_PASSWORD", "PDF password required or incorrect", null) }
            } catch (e: Exception) {
                runOnUiThread { result.error("PDF_FAILED", e.message ?: "PDF operation failed", null) }
            }
        }
    }

    override fun onPostResume() {''')
write('tool/android_overlay/MainActivity.kt',s)
write('lib/native_pdf.dart','''import 'dart:io';
import 'package:file_picker/file_picker.dart';
import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:printing/printing.dart';

const pdfChannel=MethodChannel('taba/native');
Future<String?> pdfPassword(BuildContext context,{bool protecting=false})async{
  final c=TextEditingController();
  final result=await showDialog<String>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update)=>AlertDialog(title:Text(protecting?'حماية الملف بكلمة مرور':'كلمة مرور PDF'),content:TextField(controller:c,obscureText:true,enableSuggestions:false,autocorrect:false,maxLength:100,onChanged:(_)=>update((){}),decoration:InputDecoration(labelText:'كلمة المرور',helperText:protecting?'٨ أحرف على الأقل؛ احتفظ بها في مكان آمن':null)),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:protecting&&c.text.length<8?null:()=>Navigator.pop(ctx,c.text),child:const Text('متابعة'))])));
  c.dispose();return result;
}
Future<Uint8List> protectPdfBytes(Uint8List data,String password)async{
  final result=await pdfChannel.invokeMethod<Uint8List>('pdfProtect',{'bytes':data,'password':password});
  if(result==null)throw StateError('تعذر تشفير PDF');return result;
}
class _PdfInput{
  final Uint8List bytes;final String name,password;
  const _PdfInput(this.bytes,this.name,this.password);
}
class _OriginalPage{
  final _PdfInput input;final int page,turns;
  const _OriginalPage(this.input,this.page,{this.turns=0});
  _OriginalPage rotate()=>_OriginalPage(input,page,turns:(turns+1)%4);
}
class OriginalPdfTools extends StatefulWidget{
  const OriginalPdfTools({super.key});
  @override State<OriginalPdfTools> createState()=>_OriginalPdfToolsState();
}
class _OriginalPdfToolsState extends State<OriginalPdfTools>{
  final inputs=<_PdfInput>[],pages=<_OriginalPage>[];
  final selected=<_OriginalPage>{};
  bool busy=false,protect=false;String? error;
  Future<void> run(Future<void> Function() f)async{if(busy)return;setState((){busy=true;error=null;});try{await f();}catch(e){if(mounted)setState(()=>error='تعذر إتمام العملية: '+e.toString());}finally{if(mounted)setState(()=>busy=false);}}
  Future<void> importFiles()async{
    final result=await FilePicker.platform.pickFiles(allowMultiple:true,type:FileType.custom,allowedExtensions:['pdf'],withData:false);
    if(result==null)return;
    for(final file in result.files){
      if(!mounted)return;
      if(file.path==null||file.size>45*1024*1024||inputs.length>=20||inputs.fold<int>(0,(n,a)=>n+a.bytes.length)+file.size>64*1024*1024)throw StateError('تجاوز حد الملفات في الجلسة');
      final bytes=await File(file.path!).readAsBytes();var password='';
      Map<dynamic,dynamic>? info;
      try{info=await pdfChannel.invokeMapMethod('pdfCount',{'bytes':bytes,'password':password});}
      on PlatformException catch(e){
        if(e.code!='PDF_PASSWORD')rethrow;
        if(!mounted)return;final supplied=await pdfPassword(context);if(supplied==null)continue;password=supplied;
        info=await pdfChannel.invokeMapMethod('pdfCount',{'bytes':bytes,'password':password});
      }
      final count=info?['count'] as int? ?? 0;
      if(count<=0||pages.length+count>500)throw StateError('الحد الأقصى ٥٠٠ صفحة');
      final input=_PdfInput(bytes,file.name,password),added=List.generate(count,(i)=>_OriginalPage(input,i));
      if(mounted)setState((){inputs.add(input);pages.addAll(added);selected.addAll(added);});
    }
  }
  void move(int i,int delta){final to=i+delta;if(to<0||to>=pages.length)return;setState(()=>pages.insert(to,pages.removeAt(i)));}
  void rotate(int i){setState((){final old=pages[i],next=old.rotate();pages[i]=next;if(selected.remove(old))selected.add(next);});}
  Future<void> output(bool share)async{
    if(selected.isEmpty)return;
    String? password;
    if(protect){password=await pdfPassword(context,protecting:true);if(password==null)return;}
    final list=pages.where(selected.contains).toList(),used=list.map((p)=>p.input).toSet().toList();
    final bytes=await pdfChannel.invokeMethod<Uint8List>('pdfTransform',{
      'documents':[for(final input in used){'bytes':input.bytes,'password':input.password}],
      'pages':[for(final page in list){'document':used.indexOf(page.input),'page':page.page,'turns':page.turns}],
      'protect':password,
    });
    if(bytes==null)throw StateError('تعذر إنشاء PDF');
    if(share){await Printing.sharePdf(bytes:bytes,filename:'Taba-original.pdf');}
    else{await FilePicker.platform.saveFile(dialogTitle:'حفظ PDF',fileName:'Taba-original.pdf',type:FileType.custom,allowedExtensions:['pdf'],bytes:bytes);}
  }
  @override Widget build(BuildContext context)=>Scaffold(appBar:AppBar(title:const Text('معالجة PDF الأصلية')),body:SafeArea(child:Column(children:[
    if(busy)const LinearProgressIndicator(),
    Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      const Text('دمج واستخراج وترتيب وتدوير الصفحات دون تحويل محتواها إلى صور. لا تُحفظ التوقيعات الرقمية أو بنية النماذج والتنقل الخاصة بالمستند.'),
      if(error!=null)Text(error!,style:TextStyle(color:Theme.of(context).colorScheme.error)),
      FilledButton.icon(onPressed:busy?null:()=>run(importFiles),icon:const Icon(Icons.add),label:const Text('إضافة ملفات PDF')),
      CheckboxListTile(title:Text('تحديد الكل · '+selected.length.toString()+' / '+pages.length.toString()),value:pages.isNotEmpty&&selected.length==pages.length,onChanged:busy||pages.isEmpty?null:(v)=>setState((){selected.clear();if(v==true)selected.addAll(pages);})),
    ])),
    Expanded(child:ListView.builder(itemCount:pages.length,itemBuilder:(ctx,i){
      final page=pages[i];
      return Card(margin:const EdgeInsets.symmetric(horizontal:12,vertical:4),child:Column(children:[
        CheckboxListTile(value:selected.contains(page),onChanged:busy?null:(v)=>setState((){if(v==true){selected.add(page);}else{selected.remove(page);}}),title:Text(page.input.name,maxLines:1,overflow:TextOverflow.ellipsis),subtitle:Text('صفحة '+(page.page+1).toString()+' · '+(page.turns*90).toString()+'°')),
        Row(mainAxisAlignment:MainAxisAlignment.spaceEvenly,children:[
          IconButton(tooltip:'نقل للأعلى',onPressed:busy||i==0?null:()=>move(i,-1),icon:const Icon(Icons.arrow_upward)),
          IconButton(tooltip:'نقل للأسفل',onPressed:busy||i==pages.length-1?null:()=>move(i,1),icon:const Icon(Icons.arrow_downward)),
          IconButton(tooltip:'تدوير',onPressed:busy?null:()=>rotate(i),icon:const Icon(Icons.rotate_right)),
          IconButton(tooltip:'إزالة',onPressed:busy?null:()=>setState(()=>selected.remove(pages.removeAt(i))),icon:const Icon(Icons.delete_outline))
        ])
      ]));
    })),
    Padding(padding:const EdgeInsets.all(12),child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
      SwitchListTile(title:const Text('حماية بكلمة مرور AES-256'),value:protect,onChanged:busy?null:(v)=>setState(()=>protect=v)),
      FilledButton.icon(onPressed:busy||selected.isEmpty?null:()=>run(()=>output(false)),icon:const Icon(Icons.save_outlined),label:const Text('حفظ الصفحات المحددة')),
      OutlinedButton.icon(onPressed:busy||selected.isEmpty?null:()=>run(()=>output(true)),icon:const Icon(Icons.share),label:const Text('مشاركة'))
    ]))
  ])));
}
''')
s=(root/'lib/pdf_tools.dart').read_text()
s=replace(s,"import 'package:printing/printing.dart';","import 'package:printing/printing.dart';\nimport 'native_pdf.dart';\nimport 'editor.dart';")
s=replace(s,'bool busy=false,numbers=false,booklet=false;','bool busy=false,numbers=false,booklet=false,protect=false;\n  String pageSize=\'original\';')
s=replace(s,'  Future<Uint8List?> watermarkBytes()async{','''  Future<void> cropPage(int index)async{
    final old=pages[index],bytes=await compute(rasterJpeg,(bytes:old.bytes,turns:old.turns,quality:95));
    if(!mounted)return;
    final result=await Navigator.push<CropResult>(context,MaterialPageRoute(builder:(_)=>CropEditor(source:bytes)));
    if(result==null||!mounted)return;
    final size=await compute(rasterSize,result.bytes);
    if(!mounted)return;
    final w=old.turns.isOdd?old.height:old.width,h=old.turns.isOdd?old.width:old.height,ratio=size[0]/size[1];
    final newW=ratio>w/h?w:h*ratio,newH=ratio>w/h?w/ratio:h;
    final next=PdfPageEntry(result.bytes,newW,newH,old.title);
    setState((){pages[index]=next;if(selected.remove(old))selected.add(next);});
  }
  Future<Uint8List?> watermarkBytes()async{''')
s=replace(s,'add(PdfPageFormat(rotated?p.height:p.width,rotated?p.width:p.height),image(i));','''final format=switch(pageSize){'A3'=>PdfPageFormat.a3,'A4'=>PdfPageFormat.a4,'A5'=>PdfPageFormat.a5,'Letter'=>PdfPageFormat.letter,_=>PdfPageFormat(rotated?p.height:p.width,rotated?p.width:p.height)};
        add(format,image(i));''')
s=replace(s,'    final data=await document();\n    if(action==','''    var data=await document();
    if(protect&&action!='print'){
      if(!mounted)return;final password=await pdfPassword(context,protecting:true);if(password==null)return;
      data=await protectPdfBytes(data,password);
    }
    if(action==''')
s=replace(s,'  Future<void> saveImage()async{','  Future<void> saveImage(String extension)async{')
s=replace(s,"final p=selected.first,bytes=await compute(rasterJpeg,(bytes:p.bytes,turns:p.turns,quality:quality));","final p=selected.first,bytes=extension=='png'?await compute(rasterPng,(bytes:p.bytes,turns:p.turns,quality:quality)):await compute(rasterJpeg,(bytes:p.bytes,turns:p.turns,quality:quality));")
s=replace(s,"fileName:'Taba-page.jpg',type:FileType.custom,allowedExtensions:['jpg']","fileName:'Taba-page.'+extension,type:FileType.custom,allowedExtensions:[extension]")
s=replace(s,"const Text('أدوات مخصصة للمستندات المصورة.","OutlinedButton.icon(onPressed:busy?null:()=>Navigator.push<void>(context,MaterialPageRoute(builder:(_)=>const OriginalPdfTools())),icon:const Icon(Icons.picture_as_pdf),label:const Text('معالجة PDF الأصلية دون تحويل إلى صور')),\n    const Text('أدوات مخصصة للمستندات المصورة.")
s=replace(s,"IconButton(tooltip:'تدوير',onPressed:busy?null:()=>rotate(i),icon:const Icon(Icons.rotate_right)),","IconButton(tooltip:'تدوير',onPressed:busy?null:()=>rotate(i),icon:const Icon(Icons.rotate_right)),\n        IconButton(tooltip:'قص ومعالجة',onPressed:busy?null:()=>run(()=>cropPage(i)),icon:const Icon(Icons.crop)),")
s=replace(s,"SwitchListTile(title:const Text('ترقيم الصفحات'),","DropdownButtonFormField<String>(initialValue:pageSize,decoration:const InputDecoration(labelText:'توحيد حجم الصفحات'),items:const [DropdownMenuItem(value:'original',child:Text('الحجم الأصلي')),DropdownMenuItem(value:'A3',child:Text('A3')),DropdownMenuItem(value:'A4',child:Text('A4')),DropdownMenuItem(value:'A5',child:Text('A5')),DropdownMenuItem(value:'Letter',child:Text('Letter'))],onChanged:busy?null:(v)=>setState(()=>pageSize=v!)),\n      SwitchListTile(title:const Text('حماية PDF عند الحفظ أو المشاركة'),subtitle:const Text('AES-256 بكلمة مرور؛ الطباعة تبقى دون حماية'),value:protect,onChanged:busy?null:(v)=>setState(()=>protect=v)),\n      SwitchListTile(title:const Text('ترقيم الصفحات'),")
s=replace(s,"()=>run(saveImage),icon:const Icon(Icons.image_outlined),label:const Text('استخراج الصفحة بصيغة JPG'))","()=>run(()=>saveImage('jpg')),icon:const Icon(Icons.image_outlined),label:const Text('استخراج الصفحة بصيغة JPG')),\n    OutlinedButton.icon(onPressed:busy||selected.length!=1?null:()=>run(()=>saveImage('png')),icon:const Icon(Icons.image_outlined),label:const Text('استخراج الصفحة بصيغة PNG'))")
s+='''
List<int> rasterSize(Uint8List bytes){final image=im.decodeImage(bytes);if(image==null)throw const FormatException('Invalid image');return [image.width,image.height];}
Uint8List rasterPng(RasterRequest request){final image=im.decodeImage(request.bytes);if(image==null)throw const FormatException('Invalid image');return im.encodePng(request.turns==0?image:im.copyRotate(image,angle:request.turns*90));}
'''
write('lib/pdf_tools.dart',s)
# Physical paper options and group-aware free placement.
s=(root/'lib/model.dart').read_text()
s=replace(s,'  final int extra;','  final int extra,background,frame;\n  final double frameWidth;')
s=replace(s,'this.extra=0});','this.extra=0,this.background=0xffffffff,this.frame=0xff195d49,this.frameWidth=0});')
s=replace(s,'int? extra}) => Paper','int? extra,int? background,int? frame,double? frameWidth}) => Paper')
s=replace(s,'extra:extra??this.extra);','extra:extra??this.extra,background:background??this.background,frame:frame??this.frame,frameWidth:frameWidth??this.frameWidth);')
s=replace(s,"'extra':extra};","'extra':extra,'background':background,'frame':frame,'frameWidth':frameWidth};")
s=replace(s,"extra:j['extra'] as int);","extra:j['extra'] as int,background:j['background'] as int? ?? 0xffffffff,frame:j['frame'] as int? ?? 0xff195d49,frameWidth:_setting(j,'frameWidth',0,0,3));")
s=replace(s,'extra>=0 && extra<=50;','extra>=0 && extra<=50 && background>=0xff000000 && background<=0xffffffff && frame>=0xff000000 && frame<=0xffffffff && frameWidth.isFinite && frameWidth>=0 && frameWidth<=3;')
s=replace(s,'final String kind,label;','final String kind,label,group;')
s=replace(s,"this.label='',this.argb=","this.label='',this.group='',this.argb=")
s=replace(s,'String? label,int? argb})=>Piece','String? label,String? group,int? argb})=>Piece')
s=replace(s,'label:label??this.label,argb:','label:label??this.label,group:group??this.group,argb:')
s=replace(s,"'label':label,'argb':argb","'label':label,'group':group,'argb':argb")
s=replace(s,"label:j['label'] as String? ?? '',argb:","label:j['label'] as String? ?? '',group:j['group'] as String? ?? '',argb:")
s=replace(s,"const ['image','text','rectangle','ellipse','line','stamp'].contains(a.kind)&&a.label.length<=500","const ['image','text','rectangle','ellipse','line','stamp','formula','table','signature'].contains(a.kind)&&a.label.length<=(a.kind=='signature'?16000:a.kind=='table'?3000:500)&&a.group.length<=80")
s=replace(s,'  bool get fits => paper.valid','''  Project moveGroup(Piece replacement){
    final old=pieces.firstWhere((a)=>a.id==replacement.id);
    if(!paper.free||old.group.isEmpty||(old.x==replacement.x&&old.y==replacement.y&&old.page==replacement.page))return copy(pieces:pieces.map((a)=>a.id==replacement.id?replacement:a).toList());
    final members=pieces.where((a)=>a.group==old.group).toList();
    if(members.any((a)=>a.locked||a.page!=old.page))throw StateError('المجموعة مقفلة أو موزعة على أكثر من صفحة');
    final dxMin=paper.margin-members.map((a)=>a.x).reduce(math.min),dyMin=paper.margin-members.map((a)=>a.y).reduce(math.min);
    final dxMax=paper.w-paper.margin-members.map((a)=>a.x+(a.id==old.id?replacement.w:a.w)*paper.scaleX).reduce(math.max);
    final dyMax=paper.h-paper.margin-members.map((a)=>a.y+(a.id==old.id?replacement.h:a.h)*paper.scaleY).reduce(math.max);
    if(dxMin>dxMax||dyMin>dyMax)throw StateError('المجموعة أكبر من الورقة');
    final dx=(replacement.x-old.x).clamp(dxMin,dxMax).toDouble(),dy=(replacement.y-old.y).clamp(dyMin,dyMax).toDouble();
    return copy(pieces:pieces.map((a)=>a.group!=old.group?a:(a.id==old.id?replacement:a).copy(x:a.x+dx,y:a.y+dy,page:replacement.page)).toList());
  }
  bool get fits => paper.valid''')
write('lib/model.dart',s)
s=(root/'lib/export.dart').read_text()
s=replace(s,'Future<Uint8List> buildPdf(Project project,Vault vault) async {','Future<Uint8List> buildPdf(Project project,Vault vault,{List<int>? pages,int copies=1}) async {')
s=replace(s,'  for(var i=0;i<project.pageCount;i++){\n    final widgets=<pw.Widget>[];','''  final order=pages??List.generate(project.pageCount,(i)=>i);
  if(order.isEmpty||order.any((i)=>i<0||i>=project.pageCount)||copies<1||copies>50||order.length*copies>500)throw StateError('نطاق الطباعة أو عدد النسخ غير صالح');
  for(final i in [for(var c=0;c<copies;c++)...order]){
    final widgets=<pw.Widget>[pw.Positioned(left:0,top:0,child:pw.Container(width:p.w*mm,height:p.h*mm,color:PdfColor.fromInt(p.background)))];''')
s=replace(s,'    doc.addPage(pw.Page(pageFormat:PdfPageFormat(p.w*mm,p.h*mm)','    if(p.frameWidth>0)widgets.add(pw.Positioned(left:0,top:0,child:pw.Container(width:p.w*mm,height:p.h*mm,decoration:pw.BoxDecoration(border:pw.Border.all(width:p.frameWidth*mm,color:PdfColor.fromInt(p.frame))))));\n    doc.addPage(pw.Page(pageFormat:PdfPageFormat(p.w*mm,p.h*mm)')
write('lib/export.dart',s)
s=(root/'lib/main.dart').read_text()
s=replace(s,'  int batchDone=0,batchTotal=0;','  int batchDone=0,batchTotal=0;\n  int printCopies=1,printFrom=1,printTo=0;\n  String printParity=\'all\';')
s=replace(s,'await commit(p.copy(pieces:p.pieces.map((b)=>b.id==a.id?a:b).toList()));','await commit(p.moveGroup(a));')
s=replace(s,'a.copy(id:newId(),locked:false,hidden:false)','a.copy(id:newId(),locked:false,hidden:false,group:\'\')')
s=replace(s,'  Future<void> layersMenu()async{','''  Future<void> groupLayers(Piece a)async{
    if(!p.paper.free||a.locked)return;
    if(a.group.isNotEmpty){await commit(p.copy(pieces:p.pieces.map((b)=>b.group==a.group?b.copy(group:''):b).toList()));return;}
    final available=p.pieces.where((b)=>b.page==a.page&&!b.locked&&b.group.isEmpty).toList();
    final ids=<String>{a.id};
    final accepted=await showDialog<bool>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update)=>AlertDialog(title:const Text('تجميع طبقات الصفحة'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[for(final b in available)CheckboxListTile(value:ids.contains(b.id),title:Text(b.kind=='image'?'مستمسك '+(p.pieces.indexOf(b)+1).toString():layerName(b.kind,b.label)),onChanged:b.id==a.id?null:(v)=>update((){if(v==true){ids.add(b.id);}else{ids.remove(b.id);}}))])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('إلغاء')),FilledButton(onPressed:ids.length<2?null:()=>Navigator.pop(ctx,true),child:const Text('تجميع'))])));
    if(accepted!=true||!mounted)return;
    final id=newId();await commit(p.copy(pieces:p.pieces.map((b)=>ids.contains(b.id)?b.copy(group:id):b).toList()));
  }
  Future<void> layersMenu()async{''')
s=replace(s,"if(!a.locked&&p.paper.free)...[\n        ListTile(leading:const Icon(Icons.flip_to_front)","if(!a.locked&&p.paper.free)...[\n        ListTile(leading:const Icon(Icons.group_work_outlined),title:Text(a.group.isEmpty?'تجميع الطبقات':'فك المجموعة'),onTap:()=>Navigator.pop(c,'group')),\n        ListTile(leading:const Icon(Icons.flip_to_front)")
s=replace(s,"case 'copy':await duplicate(a);break;}","case 'copy':await duplicate(a);break;case 'group':await groupLayers(a);break;}")
s=replace(s,"child:Container(color:Colors.white))),Positioned(left:paper.margin","child:Container(color:Color(paper.background)))),Positioned(left:paper.margin")
s=replace(s,'await replace(a.piece.copy(x:x,y:y));})))]','await replace(a.piece.copy(x:x,y:y));}))),if(paper.frameWidth>0)Positioned.fill(child:IgnorePointer(child:DecoratedBox(decoration:BoxDecoration(border:Border.all(color:Color(paper.frame),width:paper.frameWidth*scale)))))]')
s=replace(s,'return Container(color:Colors.white,child:Stack(clipBehavior:Clip.hardEdge,children:[for(final a in current.layout','return Container(color:Color(paper.background),foregroundDecoration:paper.frameWidth>0?BoxDecoration(border:Border.all(color:Color(paper.frame),width:paper.frameWidth*scale)):null,child:Stack(clipBehavior:Clip.hardEdge,children:[for(final a in current.layout')
s=replace(s,"const Text('الضبط الافتراضي ١٠٠٪.","ExpansionTile(title:const Text('خلفية وإطار الورقة'),children:[const Text('الخلفية'),Wrap(spacing:6,children:[for(final color in const [0xffffffff,0xfffff8e7,0xffeaf4ef,0xffedf2fa,0xfff8e8ed,0xffeeeeee])ChoiceChip(label:Icon(Icons.circle,color:Color(color)),selected:paper.background==color,onSelected:(_)=>setState(()=>paper=paper.copy(background:color)))]),const Text('لون الإطار'),Wrap(spacing:6,children:[for(final color in const [0xff195d49,0xff222222,0xff5269bc,0xff896b36,0xffb74b54])ChoiceChip(label:Icon(Icons.circle,color:Color(color)),selected:paper.frame==color,onSelected:(_)=>setState(()=>paper=paper.copy(frame:color)))]),Text('عرض الإطار: '+paper.frameWidth.toStringAsFixed(1)+' ملم'),Slider(value:paper.frameWidth,min:0,max:3,divisions:6,onChanged:(v)=>setState(()=>paper=paper.copy(frameWidth:v)))]),const Text('الضبط الافتراضي ١٠٠٪.")
s=replace(s,"  Future<void> output(String kind)async{final data=kind=='calibrate'?await calibrationPdf(p.paper):await buildPdf(p,v);","""  List<int> printPages(){
    final start=printFrom.clamp(1,p.pageCount),end=(printTo==0?p.pageCount:printTo).clamp(start,p.pageCount);
    return [for(var i=start;i<=end;i++)if(printParity=='all'||(printParity=='odd'&&i.isOdd)||(printParity=='even'&&i.isEven))i-1];
  }
  Future<void> printOptions()async{
    final from=TextEditingController(text:printFrom.toString()),to=TextEditingController(text:(printTo==0?p.pageCount:printTo).toString()),copies=TextEditingController(text:printCopies.toString());
    var parity=printParity;
    final answer=await showDialog<List<dynamic>>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update){
      final a=parseNum(from.text)?.round(),b=parseNum(to.text)?.round(),c=parseNum(copies.text)?.round();
      final valid=a!=null&&b!=null&&c!=null&&a>=1&&b>=a&&b<=p.pageCount&&c>=1&&c<=50;
      return AlertDialog(title:const Text('خيارات الطباعة'),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        for(final field in [('من صفحة',from),('إلى صفحة',to),('عدد النسخ',copies)])TextField(controller:field.$2,keyboardType:TextInputType.number,onChanged:(_)=>update((){}),decoration:InputDecoration(labelText:field.$1)),
        DropdownButtonFormField<String>(initialValue:parity,decoration:const InputDecoration(labelText:'الصفحات'),items:const [DropdownMenuItem(value:'all',child:Text('الكل')),DropdownMenuItem(value:'odd',child:Text('الفردية')),DropdownMenuItem(value:'even',child:Text('الزوجية'))],onChanged:(v)=>update(()=>parity=v!)),
        const Text('للطباعة اليدوية على الوجهين: اطبع الفردية ثم الزوجية، وفق اتجاه إدخال الورق في طابعتك.')
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:valid?()=>Navigator.pop(ctx,[a,b,c,parity]):null,child:const Text('تطبيق'))]);
    }));
    from.dispose();to.dispose();copies.dispose();
    if(answer!=null&&mounted)setState((){printFrom=answer[0] as int;printTo=answer[1] as int;printCopies=answer[2] as int;printParity=answer[3] as String;});
  }
  Future<void> output(String kind)async{final data=kind=='calibrate'?await calibrationPdf(p.paper):await buildPdf(p,v,pages:printPages(),copies:printCopies);""")
s=replace(s,"const SectionTitle('معاينة الطباعة'),panel(title:'أدوات PDF","const SectionTitle('معاينة الطباعة'),panel(title:'نطاق الصفحات وعدد النسخ',icon:Icons.copy_all_outlined,color:const Color(0xff5269bc),subtitle:(printPages().length*printCopies).toString()+' ورقة متوقعة · خيارات الطباعة اليدوية على الوجهين',onTap:()=>run(printOptions)),panel(title:'أدوات PDF")
write('lib/main.dart',s)
write('test/studio_group_test.dart','''import 'package:flutter_test/flutter_test.dart';
import 'package:taba/model.dart';
void main(){
  test('Grouped free layers move together within the physical paper',(){
    const p=Project(id:'p',name:'p',paper:Paper(free:true),pieces:[
      Piece(id:'a',source:'s',result:'r',x:10,y:10,w:30,h:30,group:'g'),
      Piece(id:'b',source:'s',result:'r',x:50,y:20,w:30,h:30,group:'g')
    ]);
    final next=p.moveGroup(p.pieces.first.copy(x:25,y:40));
    expect(next.pieces.last.x,65);expect(next.pieces.last.y,50);expect(next.fits,isTrue);
    final clipped=p.moveGroup(p.pieces.first.copy(x:200,y:10));expect(clipped.fits,isTrue);
  });
  test('Paper background and frame persist',(){
    const paper=Paper(background:0xffeaf4ef,frame:0xff222222,frameWidth:1.5);
    expect(Paper.fromJson(paper.toJson()).toJson(),paper.toJson());
  });
}
''')


# Studio 2.0 user-reported crop and workflow fixes.
s=(root/'lib/engine.dart').read_text()
a=s.index('List<double> detectQuad(');b=s.index('class ProcessRequest',a)
s=s[:a]+'''// Select a supported four-sided contour, not the extreme points of every
// bright foreground pixel. Multiple thresholds cover shadows and dark covers.
List<double> detectQuad(Uint8List data){
  final raw=decode(data),s=im.copyResize(raw,width:raw.width>=raw.height?360:null,height:raw.height>raw.width?360:null);
  final w=s.width,h=s.height,n=w*h;
  if(w<12||h<12)return List.of(fullQuad);
  final lum=Float32List(n);
  for(var y=0;y<h;y++){for(var x=0;x<w;x++){lum[y*w+x]=s.getPixel(x,y).luminance.toDouble();}}
  final border=<double>[for(var x=0;x<w;x++)... [lum[x],lum[(h-1)*w+x]],for(var y=1;y<h-1;y++)... [lum[y*w],lum[y*w+w-1]]]..sort();
  final med=border[border.length~/2];
  final sorted=lum.toList()..sort();
  final low=sorted[(n*.15).floor()],high=sorted[(n*.85).floor()];
  if(high-low<18)return List.of(fullQuad);
  double at(double x,double y)=>lum[y.round().clamp(0,h-1)*w+x.round().clamp(0,w-1)];
  double cross(math.Point<int> a,math.Point<int> b,math.Point<int> c)=>(b.x-a.x)*(c.y-a.y).toDouble()-(b.y-a.y)*(c.x-a.x).toDouble();
  List<math.Point<int>> hull(List<math.Point<int>> points){
    points.sort((a,b)=>a.x==b.x?a.y.compareTo(b.y):a.x.compareTo(b.x));
    final l=<math.Point<int>>[],u=<math.Point<int>>[];
    for(final p in points){while(l.length>=2&&cross(l[l.length-2],l.last,p)<=0){l.removeLast();}l.add(p);}
    for(final p in points.reversed){while(u.length>=2&&cross(u[u.length-2],u.last,p)<=0){u.removeLast();}u.add(p);}
    return [...l.take(math.max(0,l.length-1)),...u.take(math.max(0,u.length-1))];
  }
  double area(List<math.Point<int>> p){
    double total=0;for(var i=0;i<p.length;i++){final a=p[i],b=p[(i+1)%p.length];total+=a.x*b.y-a.y*b.x;}return total.abs()/2;
  }
  var bestScore=0.0;List<double>? best;
  void candidate(List<math.Point<int>> contour,int count){
    final p=hull(contour);if(p.length<4)return;
    final originalArea=area(p);
    if(originalArea<n*.09||originalArea>n*.94||count/originalArea<.38)return;
    while(p.length>4){
      var index=0;double cost=double.infinity;
      for(var i=0;i<p.length;i++){
        final v=cross(p[(i+p.length-1)%p.length],p[i],p[(i+1)%p.length]).abs();
        if(v<cost){cost=v;index=i;}
      }p.removeAt(index);
    }
    final qa=area(p);if(qa/originalArea<.79||qa<n*.085)return;
    var first=0;for(var i=1;i<4;i++){if(p[i].x/w+p[i].y/h<p[first].x/w+p[first].y/h)first=i;}
    final q=<double>[for(var i=0;i<4;i++)... [p[(first+i)%4].x/(w-1),p[(first+i)%4].y/(h-1)]];
    if(!validQuad(q))return;
    double edge=0,minSide=1,touch=0;
    for(var i=0;i<4;i++){
      final a=p[i],b=p[(i+1)%4],dx=(b.x-a.x).toDouble(),dy=(b.y-a.y).toDouble(),length=math.sqrt(dx*dx+dy*dy);
      if(length<12)return;
      final nx=-dy/length,ny=dx/length;
      double support=0;
      for(var k=1;k<=20;k++){
        final t=k/21,x=a.x+t*dx,y=a.y+t*dy;
        if(x<3||x>w-4||y<3||y>h-4){touch++;continue;}
        double strongest=0;
        for(var offset=-3;offset<=3;offset++){
          final v=(at(x+(offset+3)*nx,y+(offset+3)*ny)-at(x+(offset-3)*nx,y+(offset-3)*ny)).abs();
          strongest=math.max(strongest,v);
        }
        support+=math.min(1.0,strongest/36);
      }
      edge+=support/20;minSide=math.min(minSide,support/20);
    }
    final score=edge/4*.65+minSide*.35+math.sqrt(qa/n)*.16-touch/80*.55;
    if(minSide<.18||edge/4<.30||score<=bestScore)return;
    bestScore=score;best=q;
  }
  final thresholds=<double>{med+25,med+45,med-25,med-45,low+(high-low)*.36,low+(high-low)*.58,low+(high-low)*.72};
  final queue=Int32List(n);
  for(final threshold in thresholds.where((t)=>t>5&&t<250)){
    for(final bright in [true,false]){
      final mask=Uint8List(n);
      for(var i=0;i<n;i++){if(bright?lum[i]>=threshold:lum[i]<=threshold)mask[i]=1;}
      // Close narrow printed gaps without joining broad background areas.
      final closed=Uint8List.fromList(mask);
      for(var y=1;y<h-1;y++){for(var x=1;x<w-1;x++){
        final i=y*w+x;
        if(mask[i]==0&&((mask[i-1]==1&&mask[i+1]==1)||(mask[i-w]==1&&mask[i+w]==1)))closed[i]=1;
      }}
      for(var i=0;i<n;i++){
        if(closed[i]!=1)continue;
        var head=0,tail=1;queue[0]=i;closed[i]=2;
        final minX=List<int>.filled(h,w),maxX=List<int>.filled(h,-1);
        while(head<tail){
          final pos=queue[head++],x=pos%w,y=pos~/w;
          minX[y]=math.min(minX[y],x);maxX[y]=math.max(maxX[y],x);
          for(final next in [if(x>0)pos-1,if(x<w-1)pos+1,if(y>0)pos-w,if(y<h-1)pos+w]){
            if(closed[next]==1){closed[next]=2;queue[tail++]=next;}
          }
        }
        if(tail<n*.055||tail>n*.94)continue;
        candidate([for(var y=0;y<h;y++)if(maxX[y]>=0)... [math.Point<int>(minX[y],y),math.Point<int>(maxX[y],y)]],tail);
      }
    }
  }
  return bestScore>=.41?best!:List.of(fullQuad);
}
'''+s[b:]
write('lib/engine.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,'bool compareOriginal=false,showHistogram=false;','bool compareOriginal=false,showHistogram=false,largePreview=false;\n  List<double>? dragBase;Offset? dragOrigin;')
assert s.count('if(widget.adjustOnly)showPreview=true;')==2
s=s.replace('if(widget.adjustOnly)showPreview=true;','showPreview=true;')
s=s.replace('if(widget.adjustOnly&&thumb!=null)live.submit(spec);','if(thumb!=null)live.submit(spec);')
s=replace(s,'else if(widget.autoDetect){await auto();}','else if(widget.autoDetect){await auto();}else{live.submit(spec);}')
s=replace(s,"if(mounted)setState(()=>spec=spec.copy(quad:q));","if(mounted){setState(()=>spec=spec.copy(quad:q));if(thumb!=null)live.submit(spec);}")
s=replace(s,'if(widget.adjustOnly&&!finish){live.submit(spec);return;}','if(!finish){setState(()=>showPreview=true);live.submit(spec);return;}')
s=replace(s,'if(widget.adjustOnly)await live.cancelPendingAndDrain();','await live.cancelPendingAndDrain();')
s=replace(s,'onResult:(data){if(mounted&&!busy)setState(()=>preview=data);}','onResult:(data){if(mounted)setState(()=>preview=data);}')
s=s.replace('busy||(showPreview&&!widget.adjustOnly)','busy')
a=s.index('  void start(DragStartDetails');b=s.index('  Widget slider',a)
s=s[:a]+'''  void start(DragStartDetails d,Size s){
    final p=points(s),pos=d.localPosition-const Offset(22,22);
    final handles=[...p,for(var i=0;i<4;i++)(p[i]+p[(i+1)%4])/2];
    double best=44;handle=-2;
    for(var i=0;i<4;i++){final distance=(handles[i]-pos).distance;if(distance<best){best=distance;handle=i;}}
    if(handle==-2){best=36;for(var i=4;i<8;i++){final distance=(handles[i]-pos).distance;if(distance<best){best=distance;handle=i;}}}
    if(handle==-2){final path=Path()..addPolygon(p,true);if(path.contains(pos))handle=-1;}
    dragBase=List.of(spec.quad);dragOrigin=pos;
    setState(()=>cursor=handle>=0?handles[handle]:null);
  }
  void update(DragUpdateDetails d,Size s){
    if(handle==-2||dragBase==null||dragOrigin==null)return;
    final delta=d.localPosition-const Offset(22,22)-dragOrigin!;
    final q=moveCropHandles(dragBase!,handle,delta.dx/s.width,delta.dy/s.height);
    setState((){
      spec=spec.copy(quad:q);
      cursor=cropHandlePoint(q,handle,s);
    });
    if(thumb!=null)live.submit(spec);
  }
  void endDrag(){
    if(dragBase!=null&&!listEquals(dragBase,spec.quad)){undoStack.add(spec.copy(quad:dragBase));if(undoStack.length>60)undoStack.removeAt(0);redoStack.clear();}
    setState((){cursor=null;dragBase=null;dragOrigin=null;handle=-2;});
  }
'''+s[b:]
s=replace(s,'Expanded(flex:5,child:Container(margin:const EdgeInsets.all(12)','Expanded(flex:largePreview?20:widget.adjustOnly?8:7,child:Container(margin:const EdgeInsets.all(4)')
s=replace(s,'padding:const EdgeInsets.all(14),child:img==null?','padding:const EdgeInsets.all(4),child:img==null?')
s=replace(s,'Center(child:Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true))','SizedBox.expand(child:Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true))')
s=replace(s,'Center(child:RawImage(image:img,fit:BoxFit.contain))','SizedBox.expand(child:RawImage(image:img,fit:BoxFit.contain))')
s=replace(s,'Center(child:Image.memory(thumb!,fit:BoxFit.contain,gaplessPlayback:true))','SizedBox.expand(child:Image.memory(thumb!,fit:BoxFit.contain,gaplessPlayback:true))')
s=replace(s,'final scale=math.min((odd?c.maxHeight:c.maxWidth)/img.width,(odd?c.maxWidth:c.maxHeight)/img.height);','final scale=math.max(.01,math.min(((odd?c.maxHeight:c.maxWidth)-44)/img.width,((odd?c.maxWidth:c.maxHeight)-44)/img.height));')
s=replace(s,'SizedBox(width:s.width,height:s.height,child:GestureDetector','SizedBox(width:s.width+44,height:s.height+44,child:GestureDetector')
s=replace(s,'onPanEnd:(_)=>setState(()=>cursor=null),onPanCancel:()=>setState(()=>cursor=null)','onPanEnd:(_)=>endDrag(),onPanCancel:endDrag')
s=replace(s,'child:CustomPaint(painter:CropPainter(img,spec.quad,widget.previous,cursor))','child:Padding(padding:const EdgeInsets.all(22),child:CustomPaint(painter:CropPainter(img,spec.quad,widget.previous,cursor)))')
s=replace(s,'actions:[IconButton(tooltip:\'استعادة الأصل\'','actions:[IconButton(tooltip:largePreview?\'إظهار الأدوات\':\'تكبير المعاينة\',onPressed:()=>setState(()=>largePreview=!largePreview),icon:Icon(largePreview?Icons.fullscreen_exit:Icons.fullscreen)),IconButton(tooltip:\'استعادة الأصل\'')
s=replace(s,'if(widget.adjustOnly)...[\n    IconButton','if(widget.adjustOnly)...[\n    IconButton') if False else s
s=replace(s,"if(!widget.adjustOnly)...[OutlinedButton.icon(onPressed:busy||img==null?null:auto","if(!widget.adjustOnly)...[OutlinedButton.icon(onPressed:busy||img==null?null:(){setState(()=>showPreview=false);auto();}")
s=replace(s,'()=>setState(()=>spec=spec.copy(quad:List.of(fullQuad)))','(){setState((){spec=spec.copy(quad:List.of(fullQuad));showPreview=false;});if(thumb!=null)live.submit(spec);}')
s=replace(s,'()=>setState(()=>viewTurns=(viewTurns+1)%4)','()=>setState((){viewTurns=(viewTurns+1)%4;showPreview=false;})')
s=replace(s,"label:Text(showPreview?'تحرير':'معاينة')),","label:Text(showPreview?'تعديل الحدود':'عرض النتيجة')),if(!widget.adjustOnly&&!showPreview&&preview!=null)SizedBox(width:52,height:44,child:Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true)),")
s=replace(s,'Expanded(flex:4,child:ListView(padding:','if(!largePreview)Expanded(flex:widget.adjustOnly?3:4,child:ListView(padding:')
# Make result visible immediately while keeping the crop handles editable on demand.
s=replace(s,'showPreview=false;}),icon:const Icon(Icons.restart_alt)','showPreview=false;}),icon:const Icon(Icons.restart_alt)') if False else s
# Lens samples the true control point; intersect source without shifting its center.
s=replace(s,'c.drawImageRect(image,l,lens,Paint());','''final clipped=l.intersect(src);
      if(!clipped.isEmpty){
        final target=Rect.fromLTRB(lens.left+(clipped.left-l.left)/l.width*lens.width,lens.top+(clipped.top-l.top)/l.height*lens.height,lens.left+(clipped.right-l.left)/l.width*lens.width,lens.top+(clipped.bottom-l.top)/l.height*lens.height);
        c.drawImageRect(image,clipped,target,Paint()..filterQuality=FilterQuality.medium);
      }''')
s+='''
// Shared geometry for corner, edge and whole-quad dragging.
Offset? cropHandlePoint(List<double> q,int handle,Size size){
  if(handle<0||handle>7)return null;
  Offset p(int i)=>Offset(q[i*2]*size.width,q[i*2+1]*size.height);
  return handle<4?p(handle):(p(handle-4)+p((handle-3)%4))/2;
}
List<double> moveCropHandles(List<double> base,int handle,double dx,double dy){
  if(handle< -1||handle>7)return List.of(base);
  final ids=handle==-1?[0,1,2,3]:handle<4?[handle]:[handle-4,(handle-3)%4];
  var mx=dx,my=dy;
  for(final i in ids){
    mx=dx>=0?math.min(mx,1-base[i*2]):math.max(mx,-base[i*2]);
    my=dy>=0?math.min(my,1-base[i*2+1]):math.max(my,-base[i*2+1]);
  }
  List<double> moved(double t){
    final q=List<double>.of(base);
    for(final i in ids){q[i*2]=(base[i*2]+mx*t).clamp(0.0,1.0);q[i*2+1]=(base[i*2+1]+my*t).clamp(0.0,1.0);}
    return q;
  }
  final q=moved(1);if(validQuad(q))return q;
  double low=0,high=1;
  for(var i=0;i<14;i++){final mid=(low+high)/2;if(validQuad(moved(mid))){low=mid;}else{high=mid;}}
  return moved(low);
}
'''
write('lib/editor.dart',s)
s=(root/'lib/main.dart').read_text()
s=replace(s,'  Future<void> importFiles(bool crop)async{','''  Future<void> importPhotos()async{
    final files=await ImagePicker().pickMultiImage();
    if(files.isEmpty||!mounted)return;
    final before=p.pieces.length;
    for(final file in files){
      if(!mounted)return;
      try{await addSource(await file.readAsBytes(),crop:true);}catch(e){toast(file.name+': '+e.toString());}
    }
    if(mounted&&p.pieces.length>before)setState(()=>tab=1);
  }
  Future<void> importFiles(bool crop)async{''')
s=replace(s,"work(addMenu),height:84),const SizedBox(height:8),bento('الورقة كاملة'","work(importPhotos),height:84),const SizedBox(height:8),bento('الورقة كاملة'")
s=replace(s,'work(fullPage),height:84)]))]),','work(fullPage),height:84,wide:true)]))]),')
s=replace(s,'{double height=92,String? detail})=>SizedBox(height:height','{double height=92,String? detail,bool wide=false})=>SizedBox(height:height')
s=replace(s,'child:Column(crossAxisAlignment:CrossAxisAlignment.start,mainAxisAlignment:MainAxisAlignment.center,children:[Icon(icon,color:Colors.white,size:26)','child:wide?Row(children:[Icon(icon,color:Colors.white,size:26),const SizedBox(width:8),Expanded(child:Text(title,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(color:Colors.white,fontWeight:FontWeight.bold,fontSize:14)))]):Column(crossAxisAlignment:CrossAxisAlignment.start,mainAxisAlignment:MainAxisAlignment.center,children:[Icon(icon,color:Colors.white,size:26)')
s=replace(s,"Row(children:[Expanded(child:bento('المسح السريع'","Row(children:[Expanded(flex:2,child:bento('المسح السريع'")
s=replace(s,"Expanded(child:Column(children:[bento('استيراد الصور'","Expanded(flex:3,child:Column(children:[bento('استيراد الصور'")
s=replace(s,"SizedBox(height:120,child:Row(children:[Expanded(child:ToolCard(title:'القص'","SizedBox(height:124,child:Row(children:[Expanded(flex:2,child:ToolCard(title:'القص'")
s=replace(s,"Expanded(child:ToolCard(title:'تحسين الصور',icon:Icons.image_outlined,color:const Color(0xff387fbd),onTap:()=>go(6)))","Expanded(flex:3,child:bento('تحسين الصور',Icons.image_outlined,const Color(0xff387fbd),()=>go(6),height:124,wide:true))")
s=replace(s,'Future<void> changePaper(Paper paper)async{var pieces','Future<void> changePaper(Paper paper)async{if(paper.fullPage)paper=paper.copy(margin:0,fullFit:false,free:false,guides:false,frameWidth:0,scaleX:1,scaleY:1);var pieces')
s=replace(s,'if(paper.fullPage&&(!p.paper.fullPage||paper.fullFit!=p.paper.fullFit))','if(paper.fullPage)')
s=replace(s,'p.paper.copy(fullPage:true,free:false,margin:0,guides:false,scaleX:1,scaleY:1)','p.paper.copy(fullPage:true,fullFit:false,free:false,margin:0,guides:false,frameWidth:0,scaleX:1,scaleY:1)')
s=replace(s,'paper.copy(margin:vals[0]!,gap:','paper.copy(margin:paper.fullPage?0:vals[0]!,fullFit:paper.fullPage?false:paper.fullFit,guides:paper.fullPage?false:paper.guides,frameWidth:paper.fullPage?0:paper.frameWidth,gap:')
s=replace(s,"if(paper.fullPage)SwitchListTile(title:const Text('احتواء الصورة دون قص'),subtitle:const Text('عند إيقافه تُملأ الورقة مع قص الزوائد دون تشويه'),value:paper.fullFit,onChanged:(x)=>setState(()=>paper=paper.copy(fullFit:x))),","if(paper.fullPage)const ListTile(leading:Icon(Icons.crop_free),title:Text('ملء الورقة دون هوامش'),subtitle:Text('يُقص الزائد من الصورة دون تشويه النسب. قد تفرض الطابعة هامشاً مادياً.')),")
s=replace(s,"numberField('هامش الورقة (ملم)',fields[0]),if(!paper.fullPage)...[","if(!paper.fullPage)...[numberField('هامش الورقة (ملم)',fields[0]),")
s=replace(s,"SwitchListTile(title:const Text('علامات القص'),value:paper.guides,onChanged:(x)=>setState(()=>paper=paper.copy(guides:x))),","if(!paper.fullPage)SwitchListTile(title:const Text('علامات القص'),value:paper.guides,onChanged:(x)=>setState(()=>paper=paper.copy(guides:x))),")
s=replace(s,"ExpansionTile(title:const Text('خلفية وإطار الورقة')","if(!paper.fullPage)ExpansionTile(title:const Text('خلفية وإطار الورقة')")
s=replace(s,'Positioned(left:paper.margin*scale,top:paper.margin*scale,right:paper.margin*scale,bottom:paper.margin*scale','if(!paper.fullPage)Positioned(left:paper.margin*scale,top:paper.margin*scale,right:paper.margin*scale,bottom:paper.margin*scale')
s=s.replace('if(paper.frameWidth>0)Positioned.fill','if(!paper.fullPage&&paper.frameWidth>0)Positioned.fill')
s=s.replace('foregroundDecoration:paper.frameWidth>0?','foregroundDecoration:!paper.fullPage&&paper.frameWidth>0?')
write('lib/main.dart',s)
s=(root/'lib/model.dart').read_text()
s=replace(s,'if(p.fullPage) return List.generate(pieces.length,(i)=>Placement(pieces[i],i,p.margin,p.margin,p.w-2*p.margin,p.h-2*p.margin));','if(p.fullPage) return List.generate(pieces.length,(i)=>Placement(pieces[i].copy(fit:false),i,0,0,p.w,p.h));')
# Old saved full-page layouts may have nonzero margins; validate against effective full-page bounds.
s=s.replace('a.x>=paper.margin','a.x>=(paper.fullPage?0:paper.margin)').replace('a.y>=paper.margin','a.y>=(paper.fullPage?0:paper.margin)').replace('paper.w-paper.margin+','paper.w-(paper.fullPage?0:paper.margin)+').replace('paper.h-paper.margin+','paper.h-(paper.fullPage?0:paper.margin)+')
write('lib/model.dart',s)
s=(root/'lib/export.dart').read_text()
s=replace(s,'if(p.guides&&a.piece.kind==','if(!p.fullPage&&p.guides&&a.piece.kind==')
s=replace(s,'if(p.frameWidth>0)widgets.add','if(!p.fullPage&&p.frameWidth>0)widgets.add')
write('lib/export.dart',s)
s=(root/'test/studio_flow_test.dart').read_text()
s=replace(s,"await tester.ensureVisible(find.text('احتواء الصورة دون قص'));await tester.tap(find.text('احتواء الصورة دون قص'));await tester.pump();await tester.pump(const Duration(milliseconds:500));","expect(find.text('ملء الورقة دون هوامش'),findsOneWidget);")
s=replace(s,"expect(v.saved?.paper.fullFit,isFalse);","expect(v.saved?.paper.fullFit,isFalse);expect(v.saved?.paper.margin,0);")
write('test/studio_flow_test.dart',s)
write('test/crop_feedback_test.dart','''import 'package:flutter/material.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as im;
import 'package:taba/editor.dart';
import 'package:taba/engine.dart';
import 'package:taba/model.dart';
void main(){
  test('A corner drag retains the finger offset and lens centers on the actual handle',(){
    const q=<double>[.2,.2,.8,.2,.8,.8,.2,.8];
    final next=moveCropHandles(q,0,.05,.04);
    expect(next[0],closeTo(.25,.00001));expect(next[1],closeTo(.24,.00001));
    final pos=cropHandlePoint(next,0,const Size(400,500))!;
    expect(pos.dx,closeTo(100,.001));expect(pos.dy,closeTo(120,.001));
    expect(validQuad(moveCropHandles(q,0,.8,.9)),isTrue);
  });
  test('Edge and whole document drags preserve their geometry',(){
    const q=<double>[.2,.2,.8,.2,.8,.8,.2,.8];
    final next=moveCropHandles(q,4,0,.1);
    expect(next[1],closeTo(.3,.00001));expect(next[3],closeTo(.3,.00001));expect(next[5],.8);
    final all=moveCropHandles(q,-1,.5,.5);
    expect(all[2],1);expect(all[5],1);expect(validQuad(all),isTrue);
  });
  test('Edge detection prefers a central rectangular page over disconnected bright clutter',(){
    final image=im.Image(width:240,height:320,numChannels:3);im.fill(image,color:im.ColorRgb8(45,42,40));
    for(var y=70;y<265;y++){for(var x=48;x<194;x++){image.setPixelRgb(x,y,225,225,220);}}
    for(var y=0;y<30;y++){for(var x=195;x<240;x++){image.setPixelRgb(x,y,248,248,248);}}
    final q=detectQuad(im.encodeJpg(image));expect(validQuad(q),isTrue);
    expect(q[0],closeTo(.20,.06));expect(q[1],closeTo(.22,.06));expect(q[4],closeTo(.81,.06));expect(q[5],closeTo(.83,.06));
  });
  test('Full page uses the complete sheet even for old contained layouts',(){
    const paper=Paper(fullPage:true,fullFit:true,margin:6);
    final p=Project(id:'p',name:'p',paper:paper,pieces:const [Piece(id:'a',source:'s',result:'r')]);
    final a=p.layout.single;expect(a.x,0);expect(a.y,0);expect(a.w,paper.w);expect(a.h,paper.h);expect(a.piece.fit,isFalse);
  });
}
''')
s=(root/'pubspec.yaml').read_text()
s=replace(s,'version: 2.0.0-dev.2+9','version: 2.0.0-dev.3+10')
write('pubspec.yaml',s)

# Reserve equal space for the two adjacent tool cards, with extra width for the studio.
s=(root/'lib/main.dart').read_text()
s=replace(s,"Expanded(child:ToolCard(title:'محرر الورقة',icon:Icons.dashboard_customize_outlined,color:const Color(0xff5269bc),onTap:()=>go(1)))","Expanded(flex:2,child:ToolCard(title:'محرر الورقة',icon:Icons.dashboard_customize_outlined,color:const Color(0xff5269bc),onTap:()=>go(1)))")
write('lib/main.dart',s)
# Keep icons and titles inside the available dimensions on compact screens.
s=(root/'lib/design.dart').read_text()
s=replace(s,"Row(children:[Container(width:42,height:42,decoration:BoxDecoration(color:color,borderRadius:BorderRadius.circular(13)),child:Icon(icon,color:Colors.white,size:24)),const Spacer(),Icon(Icons.chevron_left,color:s.onSurfaceVariant,size:18)]),const Spacer(),Text(title,maxLines:3,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:14,fontWeight:FontWeight.w600,height:1.35))","LayoutBuilder(builder:(ctx,c)=>Row(children:[Container(width:c.maxWidth<62?34:42,height:42,decoration:BoxDecoration(color:color,borderRadius:BorderRadius.circular(13)),child:Icon(icon,color:Colors.white,size:24)),if(c.maxWidth>=62)...[const Spacer(),Icon(Icons.chevron_left,color:s.onSurfaceVariant,size:18)]])),const SizedBox(height:4),Expanded(child:Align(alignment:AlignmentDirectional.bottomStart,child:Text(title,maxLines:3,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:14,fontWeight:FontWeight.w600,height:1.35))))")
write('lib/design.dart',s)


# Approved home and crop studio layouts (2026-12-03).
s=(root/'lib/main.dart').read_text()
s=replace(s,"Expanded(flex:3,child:Column(children:[bento('استيراد الصور'","Expanded(flex:3,child:Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[bento('استيراد الصور'")
s=replace(s,"work(importPhotos),height:84),const SizedBox(height:8)","work(importPhotos),height:84,wide:true),const SizedBox(height:8)")
s=replace(s,"Expanded(flex:3,child:bento('تحسين الصور',Icons.image_outlined,const Color(0xff387fbd),()=>go(6),height:124,wide:true))","Expanded(flex:2,child:ToolCard(title:'تحسين الصور',icon:Icons.image_outlined,color:const Color(0xff387fbd),onTap:()=>go(6)))")
# Allow a new image in the initial crop or when editing an individual image layer.
s=replace(s,"adjustOnly:adjust)));if(r==null)return;spec=r.spec;out=r.bytes;","adjustOnly:adjust,allowPick:!adjust,normalizeLimit:qualityLimit)));if(r==null)return;spec=r.spec;out=r.bytes;replacement=r.replacementSource;")
# Existing layer replacement must store the new original as well as the rendered output.
s=replace(s,"Uint8List out;if(rotate!=null)","Uint8List out;Uint8List? replacement;if(rotate!=null)")
s=replace(s,"final id=await v.putImage(out);try{await replace(a.copy(result:id,edit:spec));}catch(_){try{await v.removeImage(id);}catch(_){}rethrow;}","""final staged=<String>[];try{
      final sourceId=replacement==null?a.source:await v.putImage(replacement);
      if(replacement!=null)staged.add(sourceId);
      final id=await v.putImage(out);staged.add(id);
      await replace(a.copy(source:sourceId,result:id,edit:spec));
    }catch(_){for(final id in staged){try{await v.removeImage(id);}catch(_){}}rethrow;}""")
# Normalization is only required for a newly picked layer image, not ordinary edits.
s=replace(s,"normalizeLimit:qualityLimit)));if(r==null)return;spec=r.spec;out=r.bytes;replacement=r.replacementSource;","replacementLimit:qualityLimit)));if(r==null)return;spec=r.spec;out=r.bytes;replacement=r.replacementSource;")
write('lib/main.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,"import 'package:flutter/foundation.dart';","import 'package:flutter/foundation.dart';\nimport 'package:image_picker/image_picker.dart';")
s=replace(s,"final Uint8List? normalizedSource;const CropResult(this.spec,this.bytes,this.another,{this.normalizedSource});","final Uint8List? normalizedSource,replacementSource;const CropResult(this.spec,this.bytes,this.another,{this.normalizedSource,this.replacementSource});")
s=replace(s,"final int? normalizeLimit;","final int? normalizeLimit,replacementLimit;final bool allowPick;")
s=replace(s,"this.normalizeLimit});","this.normalizeLimit,this.replacementLimit,this.allowPick=false});")
s=replace(s,"List<double>? dragBase;Offset? dragOrigin;","""List<double>? dragBase;Offset? dragOrigin;
  Uint8List? pickedSource;bool lensEnabled=true;Brightness? editorBrightness;
  Uint8List get activeSource=>pickedSource??widget.source;
  bool get canPick=>widget.previous.isEmpty&&(widget.normalizeLimit!=null||widget.allowPick);
  void rememberSpec(){
    undoStack.add(spec);if(undoStack.length>60)undoStack.removeAt(0);redoStack.clear();
  }
  void manual(){setState(()=>showPreview=false);}
  void wholeImage(){
    changeSpec(()=>spec=spec.copy(quad:List.of(fullQuad)));
    manual();
  }
  void resetCrop(){
    changeSpec(()=>spec=widget.adjustOnly?EditSpec(quad:List.of(widget.initial.quad)):const EditSpec());
    setState(()=>viewTurns=0);
    if(!widget.adjustOnly)manual();
  }
  Future<void> pickCropImage()async{
    if(busy||!canPick)return;
    setState(()=>busy=true);
    try{
      final file=await ImagePicker().pickImage(source:ImageSource.gallery);
      if(file==null||!mounted)return;
      final bytes=await file.readAsBytes();
      if(bytes.length>45*1024*1024)throw StateError('الصورة أكبر من ٤٥ ميغابايت');
      final data=await compute(thumbnail,bytes);
      final codec=await ui.instantiateImageCodec(data);
      final frame=await codec.getNextFrame();codec.dispose();
      await live.cancelPendingAndDrain();
      if(!mounted){frame.image.dispose();return;}
      final old=image;
      setState((){
        pickedSource=bytes;normalized=null;thumb=data;image=frame.image;
        spec=const EditSpec();preview=null;showPreview=false;viewTurns=0;
        undoStack.clear();redoStack.clear();error=null;previewError=null;previewWorking=false;
      });
      old?.dispose();live.submit(spec);
    }catch(e){if(mounted)setState(()=>error='تعذر فتح الصورة: $e');}
    finally{if(mounted)setState(()=>busy=false);}
  }
  Widget cropCard(String title,String subtitle,IconData icon,Color color,VoidCallback? action,{bool selected=false})=>Semantics(button:true,selected:selected,child:Material(
    color:action==null?Color.alphaBlend(Colors.black38,color):color,
    shape:RoundedRectangleBorder(borderRadius:BorderRadius.circular(17),side:BorderSide(color:selected?const Color(0xffb3e8d0):Colors.transparent,width:2)),
    clipBehavior:Clip.antiAlias,child:InkWell(onTap:action,child:Padding(padding:const EdgeInsets.all(9),child:Column(
      crossAxisAlignment:CrossAxisAlignment.start,children:[
        Icon(icon,color:Colors.white,size:25),const SizedBox(height:4),
        Text(title,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:12,fontWeight:FontWeight.w700,color:Colors.white)),
        Expanded(child:Align(alignment:AlignmentDirectional.bottomStart,child:Text(subtitle,maxLines:2,overflow:TextOverflow.ellipsis,style:const TextStyle(fontSize:10,color:Colors.white70))))
      ])))));
  Widget cropTabs(BuildContext context)=>Padding(padding:const EdgeInsets.fromLTRB(12,4,12,4),child:Column(children:[
    Row(children:[const Expanded(child:Text('معاينة المستند',style:TextStyle(fontWeight:FontWeight.bold))),Icon(Icons.circle,size:8,color:Theme.of(context).colorScheme.primary),const SizedBox(width:5),Text(previewWorking?'تحديث مباشر…':'معاينة مباشرة',style:const TextStyle(fontSize:11))]),
    const SizedBox(height:4),
    Row(children:[
      Expanded(child:showPreview?OutlinedButton(onPressed:busy?null:manual,child:const Text('تعديل الحدود')):FilledButton(onPressed:busy?null:manual,child:const Text('تعديل الحدود'))),
      const SizedBox(width:6),
      Expanded(child:showPreview?FilledButton(onPressed:busy||thumb==null?null:()=>render(),child:const Text('عرض النتيجة')):OutlinedButton(onPressed:busy||thumb==null?null:()=>render(),child:const Text('عرض النتيجة')))
    ])
  ]));
  Widget cropTools(BuildContext context)=>Column(crossAxisAlignment:CrossAxisAlignment.stretch,children:[
    Row(children:[const Expanded(child:Text('أدوات القص',style:TextStyle(fontSize:19,fontWeight:FontWeight.bold))),if(!showPreview&&preview!=null)SizedBox(width:42,height:32,child:Image.memory(preview!,fit:BoxFit.contain,gaplessPlayback:true))]),
    const SizedBox(height:8),
    LayoutBuilder(builder:(context,c){
      final columns=c.maxWidth<260?2:3;
      final width=(c.maxWidth-8*(columns-1))/columns;
      return Wrap(spacing:8,runSpacing:8,children:[
        for(final card in [
          cropCard('تحديد تلقائي','حدود المستند',Icons.document_scanner_outlined,const Color(0xff276c51),busy||image==null?null:(){manual();auto();}),
          cropCard('تحديد يدوي','تحريك الزوايا',Icons.crop,const Color(0xff365f91),busy?null:manual,selected:!showPreview),
          cropCard('الصورة كاملة','إلغاء حدود القص',Icons.crop_free,const Color(0xff70518d),busy?null:wholeImage),
          cropCard('تدوير الصورة','٩٠ درجة',Icons.rotate_right,const Color(0xff946529),busy||image==null?null:()=>changeSpec(()=>spec=spec.copy(angle:(spec.angle+90)%360))),
          cropCard('العدسة المكبرة',lensEnabled?'مفعّلة':'متوقفة',Icons.zoom_in,const Color(0xff287b79),busy?null:()=>setState(()=>lensEnabled=!lensEnabled),selected:lensEnabled),
          cropCard('اختيار صورة',canPick?'من الجهاز':'متاحة عند بدء قص جديد',Icons.add_photo_alternate_outlined,const Color(0xff526483),busy||!canPick?null:pickCropImage)
        ])SizedBox(width:width,height:96,child:card)
      ]);
    }),
    const SizedBox(height:8),
    Card(child:Padding(padding:const EdgeInsets.all(4),child:Row(children:[
      for(final action in [
        (title:'تراجع',icon:Icons.undo,enabled:undoStack.isNotEmpty,run:()=>travelHistory(true)),
        (title:'إعادة',icon:Icons.redo,enabled:redoStack.isNotEmpty,run:()=>travelHistory(false)),
        (title:'استعادة الأصل',icon:Icons.restart_alt,enabled:true,run:resetCrop)
      ])Expanded(child:TextButton(onPressed:busy||!action.enabled?null:action.run,style:TextButton.styleFrom(padding:const EdgeInsets.symmetric(vertical:5,horizontal:2)),child:Column(mainAxisSize:MainAxisSize.min,children:[Icon(action.icon,size:18),Text(action.title,textAlign:TextAlign.center,maxLines:2,style:const TextStyle(fontSize:11))])))
    ]))),
    const SizedBox(height:8)
  ]);
""")
s=replace(s,"final q=await compute(detectQuad,thumb??widget.source);if(mounted){setState(()=>spec=spec.copy(quad:q));","final q=await compute(detectQuad,thumb??activeSource);if(mounted){setState((){rememberSpec();spec=spec.copy(quad:q);});")
s=replace(s,"if(finish&&widget.normalizeLimit!=null){normalized??=await compute(normalizeWithQuality,NormalizeRequest(widget.source,widget.normalizeLimit!));}","""final limit=widget.normalizeLimit??(pickedSource!=null?widget.replacementLimit:null);
      if(finish&&limit!=null){normalized??=await compute(normalizeWithQuality,NormalizeRequest(activeSource,limit));}""")
s=replace(s,"finish?(normalized??widget.source):thumb!","finish?(normalized??activeSource):thumb!")
s=replace(s,"normalizedSource:normalized));","normalizedSource:normalized,replacementSource:pickedSource==null?null:(normalized??pickedSource)));")
# Theme override is local to the crop screen, leaving the rest of the app unchanged.
s=replace(s,"@override Widget build(BuildContext context){final img=image;return Scaffold(appBar:AppBar(title:Text(widget.adjustOnly?'استوديو تحسين الصور':'استوديو القص والتصحيح'),actions:[","""@override Widget build(BuildContext context){
    if(editorBrightness==null)return buildEditor(context);
    return Theme(data:tabaTheme(editorBrightness!),child:Builder(builder:buildEditor));
  }
  Widget buildEditor(BuildContext context){final img=image;return Scaffold(appBar:AppBar(title:Text(widget.adjustOnly?'استوديو تحسين الصور':'استوديو القص'),actions:[if(!widget.adjustOnly)IconButton(tooltip:'تبديل المظهر',onPressed:()=>setState(()=>editorBrightness=Theme.of(context).brightness==Brightness.dark?Brightness.light:Brightness.dark),icon:Icon(Theme.of(context).brightness==Brightness.dark?Icons.light_mode_outlined:Icons.dark_mode_outlined)),""")
s=replace(s,"IconButton(tooltip:'استعادة الأصل',onPressed:busy?null:()=>changeSpec((){spec=widget.adjustOnly?EditSpec(quad:List.of(widget.initial.quad)):const EditSpec();showPreview=false;}),icon:const Icon(Icons.restart_alt))","if(widget.adjustOnly||largePreview)IconButton(tooltip:'استعادة الأصل',onPressed:busy?null:resetCrop,icon:const Icon(Icons.restart_alt))")
s=replace(s,"Expanded(flex:largePreview?20:widget.adjustOnly?8:7,child:Container","if(!widget.adjustOnly)cropTabs(context),Expanded(flex:largePreview?20:widget.adjustOnly?8:7,child:Container")
s=replace(s,"CropPainter(img,spec.quad,widget.previous,cursor)","CropPainter(img,spec.quad,widget.previous,lensEnabled?cursor:null)")
a=s.index("    Padding(padding:const EdgeInsets.symmetric(horizontal:8),child:Wrap")
b=s.index("    if(!largePreview)Expanded",a)
# Keep the original enhancement-specific history and comparison controls.
old=s[a:b]
old=old[:old.index("if(!widget.adjustOnly)...[OutlinedButton.icon")]+"])),\n"
s=s[:a]+"    if(widget.adjustOnly)"+old.lstrip()+s[b:]
s=replace(s,"if(!largePreview)Expanded(flex:widget.adjustOnly?3:4,child:ListView(padding:const EdgeInsets.symmetric(horizontal:16),children:[Card(","""if(!widget.adjustOnly)Padding(padding:const EdgeInsets.symmetric(horizontal:12,vertical:4),child:Text(showPreview?'نتيجة القص المباشرة':'اسحب الزوايا أو منتصف الحواف لضبط حدود المستند',textAlign:TextAlign.center,style:const TextStyle(fontSize:11))),
    if(!largePreview)Expanded(flex:widget.adjustOnly?3:5,child:ListView(padding:const EdgeInsets.symmetric(horizontal:12),children:[if(!widget.adjustOnly)cropTools(context),if(!widget.adjustOnly)ExpansionTile(title:const Text('أدوات متقدمة'),leading:const Icon(Icons.tune),children:advancedTools(context))else ...advancedTools(context)])),
    Padding(padding:const EdgeInsets.all(10),child:Row(children:[
      if(!widget.adjustOnly)Expanded(child:OutlinedButton(onPressed:busy?null:()=>Navigator.pop(context),child:const Text('إلغاء'))),
      if(!widget.adjustOnly)const SizedBox(width:8),
      if(widget.multiple)Expanded(child:OutlinedButton(onPressed:busy||img==null?null:()=>render(finish:true,another:true),child:const Text('إضافة وقص آخر',textAlign:TextAlign.center))),
      if(widget.multiple)const SizedBox(width:8),
      Expanded(flex:2,child:FilledButton.icon(onPressed:busy||img==null?null:()=>render(finish:true),icon:const Icon(Icons.check),label:Text(widget.adjustOnly?'اعتماد':'اعتماد القص')))
    ]))])));}
  List<Widget> advancedTools(BuildContext context)=>[if(!widget.adjustOnly)OutlinedButton.icon(onPressed:busy||image==null?null:()=>setState((){viewTurns=(viewTurns+1)%4;showPreview=false;}),icon:const Icon(Icons.rotate_90_degrees_cw),label:const Text('تدوير المصدر للعرض')),Card(""")
s=replace(s,"    ])))])),Padding(padding:const EdgeInsets.all(10),child:Row(children:[if(widget.multiple)Expanded(child:OutlinedButton(onPressed:busy||img==null?null:()=>render(finish:true,another:true),child:const Text('إضافة وقص آخر'))),const SizedBox(width:8),Expanded(child:FilledButton.icon(onPressed:busy||img==null?null:()=>render(finish:true),icon:const Icon(Icons.check),label:const Text('اعتماد')))]))])));}","    ])))];")
write('lib/editor.dart',s)
s=(root/'pubspec.yaml').read_text()
s=replace(s,'version: 2.0.0-dev.3+10','version: 2.0.0-dev.4+11')
write('pubspec.yaml',s)


# Studio 2.1: selected scanner, crop, enhancement and identity workflows.
s=(root/'lib/scanner.dart').read_text()
s=replace(s,'final bool useSystem;','final bool useSystem;\n  final List<Uint8List> pages;')
s=replace(s,'const ScanCapture(this.bytes):useSystem=false;','const ScanCapture(this.bytes):useSystem=false,pages=const [];\n  const ScanCapture.batch(this.pages):bytes=null,useSystem=false;')
s=replace(s,'const ScanCapture.systemCamera():bytes=null,useSystem=true;','const ScanCapture.systemCamera():bytes=null,useSystem=true,pages=const [];')
s=replace(s,'final bool document;','final bool document,batch;')
s=replace(s,'required this.document});','required this.document,this.batch=false});')
s=replace(s,'int stable=0,epoch=0;','''int stable=0,epoch=0;
  final captures=<Uint8List>[];
  int capturedBytes=0;
  bool awaitNewPage=false;
  void finishBatch(){
    if(capturing||captures.isEmpty)return;
    Navigator.pop(context,ScanCapture.batch(List.of(captures)));
  }
  void removeLast(){
    if(capturing||captures.isEmpty)return;
    setState((){capturedBytes-=captures.removeLast().length;awaitNewPage=false;stable=0;});
  }''')
s=replace(s,'final ready=quality.document&&!quality.blurred;','''if(awaitNewPage&&(!quality.document||diff>12)){awaitNewPage=false;stable=0;}
    final ready=quality.document&&!quality.blurred&&!awaitNewPage;''')
s=replace(s,"status=quality.dark?'زد الإضاءة'","status=awaitNewPage?'أبعد الصفحة السابقة وضع صفحة جديدة':quality.dark?'زد الإضاءة'")
s=replace(s,'if(!mounted)return;accepted=true;Navigator.pop(context,ScanCapture(bytes));','''if(!mounted)return;
      if(widget.batch){
        if(captures.length>=12||capturedBytes+bytes.length>90*1024*1024){
          setState(()=>status='بلغت حد الدفعة؛ اعتمد الصفحات ثم ابدأ دفعة أخرى');
          return;
        }
        setState((){captures.add(bytes);capturedBytes+=bytes.length;awaitNewPage=true;status='تم التقاط الصفحة '+captures.length.toString();});
      }else{accepted=true;Navigator.pop(context,ScanCapture(bytes));}''')
s=replace(s,'if(mounted&&!accepted){setState((){capturing=false;stable=0;previous=null;});await startStream();}','if(mounted&&!accepted){setState((){capturing=false;stable=0;if(!awaitNewPage)previous=null;});await startStream();}')
s=replace(s,'if(awaitNewPage&&(!quality.document||diff>12))','if(awaitNewPage&&(!quality.document||(previous!=null&&diff>12)))')
# Keep manual capture possible, but prevent duplicate auto-capture until the page changes.
s=replace(s,'if(c==null||capturing||!c.value.isInitialized)return;','if(c==null||capturing||!c.value.isInitialized)return;\n    if(widget.batch&&(captures.length>=12||capturedBytes>=90*1024*1024)){setState(()=>status=\'اعتمد الدفعة الحالية أولاً\');return;}')
s=replace(s,"if(capturing)const LinearProgressIndicator(),","""if(capturing)const LinearProgressIndicator(),
      if(widget.batch)Padding(padding:const EdgeInsets.symmetric(horizontal:12,vertical:4),child:Row(children:[
        Expanded(child:Text('الصفحات الملتقطة: '+captures.length.toString()+' / 12')),
        IconButton(tooltip:'حذف آخر التقاط',onPressed:capturing||captures.isEmpty?null:removeLast,icon:const Icon(Icons.delete_outline)),
        FilledButton(onPressed:capturing||captures.isEmpty?null:finishBatch,child:const Text('اعتماد الدفعة'))
      ])),""")
# Do not switch camera while a captured batch would be lost.
s=s.replace(s,"onPressed:capturing?null:()=>Navigator.pop(context,const ScanCapture.systemCamera())","onPressed:capturing||captures.isNotEmpty?null:()=>Navigator.pop(context,const ScanCapture.systemCamera())") if s.count("onPressed:capturing?null:()=>Navigator.pop(context,const ScanCapture.systemCamera())")==1 else s.replace("onPressed:capturing?null:()=>Navigator.pop(context,const ScanCapture.systemCamera())","onPressed:capturing||captures.isNotEmpty?null:()=>Navigator.pop(context,const ScanCapture.systemCamera())")
write('lib/scanner.dart',s)
s=(root/'lib/main.dart').read_text()
s=replace(s,'document:mode!=ScanMode.photo&&mode!=ScanMode.original&&mode!=ScanMode.book)))','document:mode!=ScanMode.photo&&mode!=ScanMode.original&&mode!=ScanMode.book,batch:mode==ScanMode.batch)))')
s=replace(s,'Uint8List? bytes=captured.bytes;','''if(captured.pages.isNotEmpty){
        for(final bytes in captured.pages){
          if(!mounted)return;
          try{await addSource(bytes,crop:crop,mode:mode);}catch(e){toast('تعذر معالجة إحدى الصفحات: $e');}
        }
        return;
      }
      Uint8List? bytes=captured.bytes;''')
s=replace(s,'  Future<void> scanOptions() async {','''  Future<void> identityStudio()async{
    var name=presets.keys.first;
    var mode='faces';
    var copies=1;
    final accepted=await showDialog<bool>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update)=>AlertDialog(
      title:const Text('استوديو المستمسكات'),
      content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        DropdownButtonFormField<String>(initialValue:name,isExpanded:true,decoration:const InputDecoration(labelText:'نوع المستمسك'),items:[for(final k in presets.keys)DropdownMenuItem(value:k,child:Text(k,overflow:TextOverflow.ellipsis))],onChanged:(v){if(v!=null)update(()=>name=v);}),
        const SizedBox(height:8),Text('القياس: '+presets[name]![0].toString()+' × '+presets[name]![1].toString()+' ملم',textDirection:TextDirection.ltr),
        RadioGroup<String>(groupValue:mode,onChanged:(v){if(v!=null)update(()=>mode=v);},child:Column(children:[
          RadioListTile(value:'faces',title:const Text('تصوير الوجهين'),subtitle:const Text('أمامي ثم خلفي'),contentPadding:EdgeInsets.zero),
          RadioListTile(value:'gallery',title:const Text('استيراد مستمسكات'),contentPadding:EdgeInsets.zero),
          RadioListTile(value:'photo',title:const Text('صورة شخصية وتكرارها'),contentPadding:EdgeInsets.zero)
        ])),
        if(mode=='photo')DropdownButtonFormField<int>(initialValue:copies,decoration:const InputDecoration(labelText:'عدد النسخ'),items:[for(final n in [1,2,4,6,8,12,16,24])DropdownMenuItem(value:n,child:Text('$n'))],onChanged:(v){if(v!=null)update(()=>copies=v);}),
        const SizedBox(height:8),const Text('سيُنشأ مشروع مستقل على A4. راجع القياس والطباعة بالحجم الفعلي.')
      ])),
      actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(ctx,true),child:const Text('بدء المشروع'))]
    )));
    if(accepted!=true||!mounted)return;
    final d=presets[name]!;
    final paper=Paper(cardW:d[0],cardH:d[1]);
    if(!paper.valid){toast('القياس لا يناسب الورقة');return;}
    final project=Project(id:newId(),name:name,paper:paper);
    await v.save(project);archives=[project,...archives];await openProject(project);
    if(!mounted)return;
    if(mode=='faces'){await camera(mode:ScanMode.idCard);}
    else if(mode=='gallery'){await importPhotos();}
    else{
      final file=await ImagePicker().pickImage(source:ImageSource.gallery);
      if(file==null||!mounted)return;
      await addSource(await file.readAsBytes(),crop:true,mode:ScanMode.photo);
      if(!mounted||p.pieces.isEmpty)return;
      final original=p.pieces.first;
      if(copies>1)await commit(p.copy(pieces:[original,for(var i=1;i<copies;i++)original.copy(id:newId())]));
    }
  }
  Future<void> scanOptions() async {''')
s=replace(s,"const SectionTitle('القوالب والطباعة'),Row(children:","const SectionTitle('القوالب والطباعة'),panel(title:'استوديو المستمسكات',icon:Icons.badge_outlined,color:const Color(0xff327a78),subtitle:'الوجهين • القياسات • الصور الشخصية',onTap:()=>run(identityStudio)),const SizedBox(height:8),Row(children:")
write('lib/main.dart',s)

s=(root/'lib/engine.dart').read_text()
s+='''
// Crop aspect ratios are expressed in physical image pixels, not normalized coordinates.
List<double> ratioQuad(List<double> q,int width,int height,double ratio){
  if(!validQuad(q)||width<2||height<2||!ratio.isFinite||ratio<=0)return List.of(q);
  final xs=[q[0],q[2],q[4],q[6]],ys=[q[1],q[3],q[5],q[7]];
  final l=xs.reduce(math.min),r=xs.reduce(math.max),t=ys.reduce(math.min),b=ys.reduce(math.max);
  final cx=(l+r)/2,cy=(t+b)/2;
  final w=math.min(r-l,(b-t)*height*ratio/width),h=w*width/(height*ratio);
  final result=[cx-w/2,cy-h/2,cx+w/2,cy-h/2,cx+w/2,cy+h/2,cx-w/2,cy+h/2];
  return validQuad(result)?result:List.of(q);
}
const enhancementProfiles=<String,EditSpec>{
  'تبييض الورق':EditSpec(shadow:true,cleanup:.75,contrast:1.10),
  'النص الباهت':EditSpec(shadow:true,ink:.45,contrast:1.24,sharpness:.18),
  'القلم الرصاص':EditSpec(shadow:true,shadowStrength:.65,contrast:1.35,sharpness:.30,ink:.25),
  'وثائق قديمة':EditSpec(shadow:true,warmth:-.15,saturation:.72,cleanup:.35,contrast:1.10),
  'الأختام الملونة':EditSpec(shadow:true,shadowStrength:.40,saturation:1.12,contrast:1.06),
  'الأصل':EditSpec()
};
'''
write('lib/engine.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,"import 'dart:async';","import 'dart:async';\nimport 'dart:convert';\nimport 'package:flutter_secure_storage/flutter_secure_storage.dart';")
s=replace(s,'bool previewWorking=false;String? previewError;','''bool previewWorking=false;String? previewError;
  static const profileStorage=FlutterSecureStorage();
  static const profileKey='taba-custom-enhancements-v1';
  final customProfiles=<String,EditSpec>{};
  Future<void> loadProfiles()async{
    try{
      final raw=await profileStorage.read(key:profileKey);
      if(raw==null||!mounted)return;
      final map=jsonDecode(raw) as Map<String,dynamic>;
      setState((){for(final e in map.entries)customProfiles[e.key]=EditSpec.fromJson(Map<String,dynamic>.from(e.value as Map));});
    }catch(_){}
  }
  Future<void> saveProfile()async{
    final c=TextEditingController();
    final name=await showDialog<String>(context:context,builder:(ctx)=>AlertDialog(title:const Text('حفظ قالب تحسين'),content:TextField(controller:c,maxLength:40,decoration:const InputDecoration(labelText:'اسم القالب')),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),FilledButton(onPressed:()=>Navigator.pop(ctx,c.text.trim()),child:const Text('حفظ'))]));
    c.dispose();
    if(!mounted||name==null||name.isEmpty)return;
    if(customProfiles.length>=20&&!customProfiles.containsKey(name)){setState(()=>previewError='الحد الأقصى ٢٠ قالباً');return;}
    final next={...customProfiles,name:const EditSpec().toneFrom(spec)};
    try{await profileStorage.write(key:profileKey,value:jsonEncode(next.map((k,v)=>MapEntry(k,v.toJson()))));if(mounted)setState(()=>customProfiles[name]=next[name]!);}
    catch(e){if(mounted)setState(()=>previewError='تعذر حفظ القالب: $e');}
  }
  Future<void> deleteProfile(String name)async{
    final next=Map<String,EditSpec>.of(customProfiles)..remove(name);
    try{await profileStorage.write(key:profileKey,value:jsonEncode(next.map((k,v)=>MapEntry(k,v.toJson()))));if(mounted)setState(()=>customProfiles.remove(name));}
    catch(e){if(mounted)setState(()=>previewError='تعذر حذف القالب: $e');}
  }
  void chooseRatio(double ratio){
    final img=image;if(img==null)return;
    changeSpec(()=>spec=spec.copy(quad:ratioQuad(spec.quad,img.width,img.height,ratio)));
    manual();
  }
  Widget ratioTools()=>Card(child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    const Text('نسب القص بالقياسات',style:TextStyle(fontWeight:FontWeight.bold)),
    const Text('تطبيق إطار مستطيل بالنسب المحددة؛ يمكنك تعديل الحدود بعد ذلك.'),
    Wrap(spacing:6,children:[for(final r in const [('١:١',1.0),('٣:٤',.75),('٢:٣',2/3),('A4',210/297),('هوية',85.6/54),('١٦:٩',16/9)])ActionChip(label:Text(r.$1),onPressed:busy||image==null?null:()=>chooseRatio(r.$2))])
  ])));
  Widget profileTools()=>Card(child:Padding(padding:const EdgeInsets.all(10),child:Column(crossAxisAlignment:CrossAxisAlignment.start,children:[
    const Text('مختبر التحسين · قوالب المعالجة',style:TextStyle(fontWeight:FontWeight.bold)),
    const Text('تُطبق إعدادات الألوان فقط مع إبقاء القص والأقنعة الحالية.'),
    Wrap(spacing:6,runSpacing:4,children:[for(final entry in enhancementProfiles.entries)ActionChip(label:Text(entry.key),onPressed:busy?null:()=>changeSpec(()=>spec=spec.toneFrom(entry.value)))]),
    for(final entry in customProfiles.entries)ListTile(contentPadding:EdgeInsets.zero,title:Text(entry.key),onTap:busy?null:()=>changeSpec(()=>spec=spec.toneFrom(entry.value)),trailing:IconButton(tooltip:'حذف القالب',onPressed:busy?null:()=>deleteProfile(entry.key),icon:const Icon(Icons.delete_outline))),
    OutlinedButton.icon(onPressed:busy?null:saveProfile,icon:const Icon(Icons.bookmark_add_outlined),label:const Text('حفظ إعداداتي كقالب'))
  ])));''')
s=replace(s,'@override void initState(){super.initState();_init();}','@override void initState(){super.initState();_init();unawaited(loadProfiles());}')
s=replace(s,'List<Widget> advancedTools(BuildContext context)=>[if(!widget.adjustOnly)OutlinedButton.icon','List<Widget> advancedTools(BuildContext context)=>[if(!widget.adjustOnly)ratioTools(),profileTools(),if(!widget.adjustOnly)OutlinedButton.icon')
write('lib/editor.dart',s)

write('test/studio_21_test.dart','''import 'package:flutter_test/flutter_test.dart';
import 'package:taba/engine.dart';
import 'package:taba/model.dart';
import 'package:taba/scanner.dart';
import 'dart:typed_data';
void main(){
  test('crop ratios use image pixel dimensions',(){
    final q=ratioQuad(fullQuad,1200,800,1);
    expect(validQuad(q),isTrue);
    expect((q[2]-q[0])*1200/((q[5]-q[1])*800),closeTo(1,.00001));
    expect(q[0],greaterThan(0));
  });
  test('enhancement templates preserve geometry and round trip',(){
    final base=EditSpec(quad:[.1,.1,.8,.1,.8,.8,.1,.8],angle:90);
    for(final preset in enhancementProfiles.values){
      final edited=base.toneFrom(preset);
      final restored=EditSpec.fromJson(edited.toJson());
      expect(restored.quad,base.quad);
      expect(restored.angle,90);
      expect(restored.shadow,preset.shadow);
    }
  });
  test('batch capture returns all selected images in order',(){
    final first=Uint8List.fromList([1]),second=Uint8List.fromList([2]);
    final result=ScanCapture.batch([first,second]);
    expect(result.pages,[first,second]);expect(result.useSystem,isFalse);
  });
  test('actual size ID faces fit on one sheet',(){
    final p=Project(id:'p',name:'id',pieces:[const Piece(id:'a',source:'a',result:'a'),const Piece(id:'b',source:'b',result:'b')]);
    expect(p.pageCount,1);expect(p.layout.first.w,85.6);expect(p.layout.last.h,54);expect(p.fits,isTrue);
  });
}
''')
s=(root/'pubspec.yaml').read_text()
s=replace(s,'version: 2.0.0-dev.4+11','version: 2.1.0-dev.1+12')
write('pubspec.yaml',s)


# Extend native crop geometry and comparison without altering existing stored projects.
s=(root/'lib/model.dart').read_text()
s=replace(s,'final List<double> quad;\n  final double brightness','final List<double> quad;\n  final String cropShape;\n  final double brightness')
s=replace(s,'const EditSpec({this.quad=fullQuad,','const EditSpec({this.quad=fullQuad,this.cropShape=\'rectangle\',')
s=replace(s,'EditSpec copy({List<double>? quad,','EditSpec copy({List<double>? quad,String? cropShape,')
s=replace(s,'=>EditSpec(quad:quad??this.quad,','=>EditSpec(quad:quad??this.quad,cropShape:cropShape??this.cropShape,')
s=replace(s,'bool get advancedIdentity=>toneIdentity','bool get advancedIdentity=>cropShape==\'rectangle\'&&toneIdentity')
s=replace(s,"toJson()=>{'quad':quad,'brightness'","toJson()=>{'quad':quad,'cropShape':cropShape,'brightness'")
s=replace(s,"factory EditSpec.fromJson(Map<String,dynamic> j)=>EditSpec(quad:","factory EditSpec.fromJson(Map<String,dynamic> j)=>EditSpec(cropShape:const ['circle','ellipse'].contains(j['cropShape'])?j['cropShape'] as String:'rectangle',quad:")
write('lib/model.dart',s)
s=(root/'lib/engine.dart').read_text()
s=replace(s,'List<double> detectQuad(Uint8List data){','''List<double> detectQuad(Uint8List data)=>_detectQuad(data);
List<double> _detectQuad(Uint8List data,{List<(double,List<double>)>? candidates}){''')
s=replace(s,'if(minSide<.18||edge/4<.30||score<=bestScore)return;\n    bestScore=score;best=q;','''if(minSide<.18||edge/4<.30)return;
    if(score>=.41)candidates?.add((score,q));
    if(score>bestScore){bestScore=score;best=q;}''')
s=replace(s,'if(e.regions.isNotEmpty)applyRegions(out,e.regions);\n  return im.encodeJpg(out,quality:95);','''if(e.regions.isNotEmpty)applyRegions(out,e.regions);
  if(e.cropShape=='circle'||e.cropShape=='ellipse'){
    final rx=e.cropShape=='circle'?math.min(out.width,out.height)/2:out.width/2;
    final ry=e.cropShape=='circle'?rx:out.height/2;
    final cx=out.width/2,cy=out.height/2;
    for(var y=0;y<out.height;y++){for(var x=0;x<out.width;x++){
      final u=(x+.5-cx)/rx,v=(y+.5-cy)/ry;
      if(u*u+v*v>1)out.setPixelRgb(x,y,255,255,255);
    }}
  }
  return im.encodeJpg(out,quality:95);''')
s+='''
double quadOverlap(List<double> a,List<double> b){
  double l(List<double> q)=>[q[0],q[2],q[4],q[6]].reduce(math.min);
  double r(List<double> q)=>[q[0],q[2],q[4],q[6]].reduce(math.max);
  double t(List<double> q)=>[q[1],q[3],q[5],q[7]].reduce(math.min);
  double bot(List<double> q)=>[q[1],q[3],q[5],q[7]].reduce(math.max);
  final overlap=math.max(0.0,math.min(r(a),r(b))-math.max(l(a),l(b)))*math.max(0.0,math.min(bot(a),bot(b))-math.max(t(a),t(b)));
  final area=math.min((r(a)-l(a))*(bot(a)-t(a)),(r(b)-l(b))*(bot(b)-t(b)));
  return area<=0?1:overlap/area;
}
List<List<double>> detectDocuments(Uint8List bytes){
  final candidates=<(double,List<double>)>[];
  _detectQuad(bytes,candidates:candidates);
  candidates.sort((a,b)=>b.$1.compareTo(a.$1));
  final result=<List<double>>[];
  for(final entry in candidates){
    if(result.length>=6)break;
    if(result.every((q)=>quadOverlap(q,entry.$2)<.20))result.add(entry.$2);
  }
  result.sort((a,b)=>((a[1]+a[3])/2-(b[1]+b[3])/2).abs()>.15?((a[1]+a[3])/2).compareTo((b[1]+b[3])/2):b[0].compareTo(a[0]));
  return result;
}
// Estimate the central gutter of an open book; fall back to the middle when the signal is weak.
double estimateBookGutter(Uint8List bytes){
  final raw=decode(bytes),small=im.copyResize(raw,width:180);
  if(small.height<20)return .5;
  final scores=<double>[];
  for(var x=0;x<small.width;x++){
    var sum=0.0;
    for(var y=small.height~/8;y<small.height*7~/8;y++){sum+=small.getPixel(x,y).luminance;}
    scores.add(sum/(small.height*7~/8-small.height~/8));
  }
  final center=scores.length~/2;
  var best=center;
  for(var x=(scores.length*.38).round();x<(scores.length*.62).round();x++){
    final local=(scores[x-1]+scores[x]+scores[x+1])/3;
    final current=(scores[best-1]+scores[best]+scores[best+1])/3;
    if(local<current)best=x;
  }
  final average=scores.reduce((a,b)=>a+b)/scores.length;
  return average-(scores[best-1]+scores[best]+scores[best+1])/3>20?best/(scores.length-1):.5;
}
'''
write('lib/engine.dart',s)
s=(root/'lib/main.dart').read_text()
s=replace(s,'var initial=scanModeEdit(mode);final previous=<List<double>>[];','''var initial=scanModeEdit(mode);
    final gutter=mode==ScanMode.book?await compute(estimateBookGutter,bytes):.5;
    if(mode==ScanMode.book)initial=initial.copy(quad:[gutter,0,1,0,1,1,gutter,1]);
    final previous=<List<double>>[];''')
s=replace(s,'initial=scanModeEdit(mode,second:true);continue;','initial=scanModeEdit(mode,second:true).copy(quad:[0,0,gutter,0,gutter,1,0,1]);continue;')
# Surface accurate print dimensions without stretching or silently substituting an official photo size.
write('lib/main.dart',s)
s=(root/'lib/editor.dart').read_text()
s=replace(s,'  void chooseRatio(double ratio){','''  Future<void> suggestMultiple()async{
    if(busy||thumb==null)return;
    setState(()=>busy=true);
    try{
      final detected=await compute(detectDocuments,thumb!);
      if(!mounted)return;
      final available=detected.where((q)=>widget.previous.every((p)=>quadOverlap(q,p)<.20)).toList();
      setState(()=>busy=false);
      if(available.isEmpty){setState(()=>previewError='لم تُكتشف حدود منفصلة موثوقة؛ استخدم القص اليدوي.');return;}
      final chosen=await showDialog<int>(context:context,builder:(ctx)=>AlertDialog(title:Text('المستندات المكتشفة: '+available.length.toString()),content:SingleChildScrollView(child:Column(mainAxisSize:MainAxisSize.min,children:[
        const Text('اختر مستنداً ثم راجع حدوده قبل الاعتماد. يمكنك إضافة وقص مستند آخر من الصورة نفسها.'),
        for(var i=0;i<available.length;i++)ListTile(leading:const Icon(Icons.crop),title:Text('مستند '+(i+1).toString()),subtitle:Text('موضع أفقي '+(available[i][0]*100).round().toString()+'٪'),onTap:()=>Navigator.pop(ctx,i))
      ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء'))]));
      if(!mounted||chosen==null)return;
      changeSpec(()=>spec=spec.copy(quad:available[chosen]));manual();
    }catch(e){if(mounted)setState(()=>previewError='تعذر اكتشاف المستندات: $e');}
    finally{if(mounted)setState(()=>busy=false);}
  }
  void chooseShape(String shape){
    final img=image;if(img==null)return;
    changeSpec(()=>spec=spec.copy(cropShape:shape,quad:shape=='circle'?ratioQuad(spec.quad,img.width,img.height,1):spec.quad));
  }
  Future<void> compareSlider()async{
    final data=thumb;if(busy||data==null)return;
    final chosen=spec;
    setState(()=>busy=true);
    try{
      final before=await compute(processImage,ProcessRequest(data,chosen.toneFrom(const EditSpec()).copy(regions:[])));
      final after=await compute(processImage,ProcessRequest(data,chosen));
      if(!mounted)return;
      setState(()=>busy=false);
      var split=.5;
      await showDialog<void>(context:context,builder:(ctx)=>StatefulBuilder(builder:(ctx,update)=>AlertDialog(
        title:const Text('مقارنة قبل وبعد'),
        content:SizedBox(width:340,child:Column(mainAxisSize:MainAxisSize.min,children:[
          AspectRatio(aspectRatio:1,child:Stack(fit:StackFit.expand,children:[
            Image.memory(after,fit:BoxFit.contain),
            ClipRect(clipper:_CompareClip(split),child:Image.memory(before,fit:BoxFit.contain)),
            LayoutBuilder(builder:(ctx,c)=>Stack(children:[Positioned(left:(c.maxWidth*split-1).clamp(0.0,math.max(0.0,c.maxWidth-2)).toDouble(),top:0,bottom:0,child:Container(width:2,color:Colors.tealAccent))]))
          ])),
          Slider(value:split,onChanged:(v)=>update(()=>split=v)),
          const Text('حرّك الفاصل لمقارنة المعالجة؛ اليسار قبل واليمين بعد.')
        ])),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إغلاق'))]
      )));
    }catch(e){if(mounted)setState(()=>previewError='تعذر إنشاء المقارنة: $e');}
    finally{if(mounted)setState(()=>busy=false);}
  }
  void chooseRatio(double ratio){''')
s=replace(s,"const Text('تطبيق إطار مستطيل بالنسب المحددة؛ يمكنك تعديل الحدود بعد ذلك.'),","""const Text('تطبيق إطار مستطيل بالنسب المحددة؛ يمكنك تعديل الحدود بعد ذلك.'),
    Wrap(spacing:6,children:[for(final e in const [('rectangle','مستطيل / حر'),('circle','دائري'),('ellipse','بيضاوي')])ChoiceChip(label:Text(e.$2),selected:spec.cropShape==e.$1,onSelected:busy||image==null?null:(_)=>chooseShape(e.$1))]),
    OutlinedButton.icon(onPressed:busy||thumb==null?null:suggestMultiple,icon:const Icon(Icons.document_scanner_outlined),label:const Text('اكتشاف عدة مستندات')),""")
s=replace(s,"const Text('تُطبق إعدادات الألوان فقط مع إبقاء القص والأقنعة الحالية.'),","""const Text('تُطبق إعدادات الألوان فقط مع إبقاء القص والأقنعة الحالية.'),
    OutlinedButton.icon(onPressed:busy||thumb==null?null:compareSlider,icon:const Icon(Icons.compare_outlined),label:const Text('مقارنة بسحب الفاصل')),""")
s+='''
class _CompareClip extends CustomClipper<Rect>{
  final double split;const _CompareClip(this.split);
  @override Rect getClip(Size size)=>Rect.fromLTWH(0,0,size.width*split,size.height);
  @override bool shouldReclip(covariant _CompareClip oldClipper)=>oldClipper.split!=split;
}
'''
write('lib/editor.dart',s)
# Check new geometry and legacy compatibility.
s=(root/'test/studio_21_test.dart').read_text()
s=replace(s,"import 'dart:typed_data';","import 'dart:typed_data';\nimport 'package:image/image.dart' as im;")
s=replace(s,"  test('actual size ID faces fit on one sheet',(){","""  test('ellipse masks pixels outside its outline and survives serialization',(){
    final image=im.Image(width:100,height:80,numChannels:3);
    im.fill(image,color:im.ColorRgb8(20,20,20));
    final e=const EditSpec(cropShape:'ellipse');
    final result=decode(processImage(ProcessRequest(im.encodeJpg(image),e)));
    expect(result.getPixel(0,0).luminance,greaterThan(230));
    expect(result.getPixel(50,40).luminance,lessThan(40));
    expect(EditSpec.fromJson(e.toJson()).cropShape,'ellipse');
    expect(EditSpec.fromJson(const EditSpec().toJson()..remove('cropShape')).cropShape,'rectangle');
  });
  test('gutter detection falls back on uniform paper',(){
    final image=im.Image(width:180,height:100,numChannels:3);im.fill(image,color:im.ColorRgb8(220,220,220));
    expect(estimateBookGutter(im.encodeJpg(image)),.5);
  });
  test('actual size ID faces fit on one sheet',(){""")
write('test/studio_21_test.dart',s)
s=(root/'pubspec.yaml').read_text()
s=replace(s,'version: 2.1.0-dev.1+12','version: 2.1.0-dev.2+13')
write('pubspec.yaml',s)


# Studio 2.1 completion: conservative local obstruction checks, text orientation and pinch crop.
# Preserve the existing templates entry position so it is reachable on small screens.
s=(root/'lib/main.dart').read_text()
s=replace(s,"const SectionTitle('القوالب والطباعة'),panel(title:'استوديو المستمسكات',icon:Icons.badge_outlined,color:const Color(0xff327a78),subtitle:'الوجهين • القياسات • الصور الشخصية',onTap:()=>run(identityStudio)),const SizedBox(height:8),Row(children:","const SectionTitle('القوالب والطباعة'),Row(children:")
s=replace(s,"const SectionTitle('المشاريع والأدوات'),panel(title:'مشاريعي'","const SizedBox(height:8),panel(title:'استوديو المستمسكات',icon:Icons.badge_outlined,color:const Color(0xff327a78),subtitle:'الوجهين • القياسات • الصور الشخصية',onTap:()=>run(identityStudio)),const SectionTitle('المشاريع والأدوات'),panel(title:'مشاريعي'")
# Ensure both actual controls are exercised, including the new entry, instead of relying on offscreen lazy-list children.
s=replace(s,"var name=presets.keys.first;\n    var mode='faces';","var name=presets.keys.first;\n    var mode='faces';") if False else s
write('lib/main.dart',s)

s=(root/'lib/scan_quality.dart').read_text()
s=replace(s,'final double mean,contrast,sharpness,coverage;\n  const ScanQuality(this.mean,this.contrast,this.sharpness,this.coverage);','''final double mean,contrast,sharpness,coverage;
  final bool possibleObstruction;
  const ScanQuality(this.mean,this.contrast,this.sharpness,this.coverage,{this.possibleObstruction=false});''')
s=replace(s,"blurred?'قد تكون الصورة غير واضحة':'';","blurred?'قد تكون الصورة غير واضحة':possibleObstruction?'قد يوجد إصبع أو جسم يغطي جزءاً من المستند':'';")
s=replace(s,'ScanQuality assessLuma(Uint8List pixels,int w,int h){','ScanQuality assessLuma(Uint8List pixels,int w,int h,{Uint8List? skinMask}){')
s=replace(s,'return ScanQuality(sum/pixels.length,(hi-lo).toDouble(),lap/((w-2)*(h-2)),different/pixels.length);','return ScanQuality(sum/pixels.length,(hi-lo).toDouble(),lap/((w-2)*(h-2)),different/pixels.length,possibleObstruction:possiblePageObstruction(pixels,w,h,skinMask:skinMask));')
s=replace(s,'final p=Uint8List(s.width*s.height);','final p=Uint8List(s.width*s.height),skin=Uint8List(s.width*s.height);')
s=replace(s,'p[y*s.width+x]=s.getPixel(x,y).luminance.round().clamp(0,255);','''final pixel=s.getPixel(x,y);
    p[y*s.width+x]=pixel.luminance.round().clamp(0,255);
    skin[y*s.width+x]=skinLikeRgb(pixel.r.toDouble(),pixel.g.toDouble(),pixel.b.toDouble())?1:0;''')
s=replace(s,'return assessLuma(p,s.width,s.height);','return assessLuma(p,s.width,s.height,skinMask:skin);')
s+='''
// Local, conservative heuristic: a large connected coloured/dark region intruding
// into a bright page from its edge. Not a semantic hand or object classifier.
bool skinLikeRgb(double r,double g,double b){
  final max=math.max(r,math.max(g,b)),min=math.min(r,math.min(g,b));
  return r>55&&g>28&&b>15&&r>g*1.10&&g>=b*.85&&r-b>18&&max-min>22;
}
bool possiblePageObstruction(Uint8List pixels,int w,int h,{Uint8List? skinMask}){
  if(w<12||h<12||pixels.length!=w*h)return false;
  // Infer a bright document bounding rectangle from sufficiently bright scan lines.
  var l=w,r=-1,t=h,b=-1;
  for(var y=0;y<h;y++){
    var count=0;
    for(var x=0;x<w;x++){if(pixels[y*w+x]>170)count++;}
    if(count>=w*.25){t=math.min(t,y);b=math.max(b,y);}
  }
  for(var x=0;x<w;x++){
    var count=0;
    for(var y=0;y<h;y++){if(pixels[y*w+x]>170)count++;}
    if(count>=h*.25){l=math.min(l,x);r=math.max(r,x);}
  }
  if(r-l<w*.35||b-t<h*.35)return false;
  final area=(r-l+1)*(b-t+1),visited=Uint8List(w*h);
  final band=math.max(1,math.min(r-l,b-t)~/15);
  bool skin(int i)=>skinMask!=null&&skinMask.length==pixels.length&&skinMask[i]!=0;
  // Analyze colored and dark connected regions independently so a finger
  // touching printed text does not inherit its long, sparse bounding box.
  for(final colored in [true,false]){
  visited.fillRange(0,visited.length,0);
  bool candidate(int i)=>colored?skin(i):pixels[i]<105;
  for(var y=t;y<=b;y++){for(var x=l;x<=r;x++){
    final i=y*w+x;if(visited[i]!=0||!candidate(i))continue;
    final queue=<int>[i];visited[i]=1;
    var edge=false,interior=0,skinCount=0,minX=x,maxX=x,minY=y,maxY=y;
    for(var k=0;k<queue.length;k++){
      final pos=queue[k],px=pos%w,py=pos~/w;
      if(px-l<=band||r-px<=band||py-t<=band||b-py<=band)edge=true;
      if(px-l>band&&r-px>band&&py-t>band&&b-py>band)interior++;
      if(skin(pos))skinCount++;
      minX=math.min(minX,px);maxX=math.max(maxX,px);minY=math.min(minY,py);maxY=math.max(maxY,py);
      for(final n in [if(px>l)pos-1,if(px<r)pos+1,if(py>t)pos-w,if(py<b)pos+w]){
        if(visited[n]==0&&candidate(n)){visited[n]=1;queue.add(n);}
      }
    }
    final solid=queue.length/((maxX-minX+1)*(maxY-minY+1));
    final minArea=colored&&skinCount>queue.length*.35 ? .022 : .045;
    if(edge&&interior>area*.012&&queue.length>area*minArea&&solid>.48&&maxX-minX>=2&&maxY-minY>=2)return true;
  }}
  }
  return false;
}

class TextAxisEstimate{
  final bool? sideways;
  final double confidence;
  const TextAxisEstimate(this.sideways,this.confidence);
}
// Text-line projection estimates the text axis, not the language or reading direction.
// A 180-degree ambiguity is intentionally not resolved from this heuristic.
TextAxisEstimate estimateTextAxis(Uint8List bytes){
  final raw=decode(bytes),small=im.copyResize(raw,width:raw.width>=raw.height?360:null,height:raw.height>raw.width?360:null);
  final w=small.width,h=small.height;if(w<20||h<20)return const TextAxisEstimate(null,0);
  final l=w~/12,r=w-l,t=h~/12,b=h-t;
  final rows=List<double>.filled(b-t,0),cols=List<double>.filled(r-l,0);
  var count=0;
  for(var y=t;y<b;y++){for(var x=l;x<r;x++){
    final p=small.getPixel(x,y).luminance;
    // Strong local contrast suppresses smooth illumination and broad photo backgrounds.
    final neighbours=(small.getPixel(math.max(0,x-5),y).luminance+small.getPixel(math.min(w-1,x+5),y).luminance+small.getPixel(x,math.max(0,y-5)).luminance+small.getPixel(x,math.min(h-1,y+5)).luminance)/4;
    if(p<155&&neighbours-p>17){rows[y-t]++;cols[x-l]++;count++;}
  }}
  if(count<(r-l)*(b-t)*.006)return const TextAxisEstimate(null,0);
  double variation(List<double> values){
    final mean=values.reduce((a,b)=>a+b)/values.length;
    if(mean<.01)return 0;
    return math.sqrt(values.fold(0.0,(sum,x)=>sum+(x-mean)*(x-mean))/values.length)/mean;
  }
  final horizontal=variation(rows),vertical=variation(cols);
  final confidence=(horizontal-vertical).abs()/(horizontal+vertical+.001);
  return confidence<.20?TextAxisEstimate(null,confidence):TextAxisEstimate(vertical>horizontal,confidence);
}
'''
write('lib/scan_quality.dart',s)

s=(root/'lib/scanner.dart').read_text()
s=replace(s,'final quality=assessLuma(bytes,w,h),diff=previous==null?255.0:frameDifference(previous!,bytes);','''final skin=Uint8List(w*h);
    if(frame.planes.length>=3){
      final u=frame.planes[1],v=frame.planes[2];
      for(var y=0;y<h;y++){for(var x=0;x<w;x++){
        final sy=(y*(frame.height-1)~/(h-1))~/2,sx=(x*(frame.width-1)~/(w-1))~/2;
        final ui=sy*u.bytesPerRow+sx*(u.bytesPerPixel??1),vi=sy*v.bytesPerRow+sx*(v.bytesPerPixel??1);
        if(ui<u.bytes.length&&vi<v.bytes.length){
          final cb=u.bytes[ui],cr=v.bytes[vi];
          skin[y*w+x]=(cb>=75&&cb<=130&&cr>=142&&cr<=180&&bytes[y*w+x]>45)?1:0;
        }
      }}
    }
    final quality=assessLuma(bytes,w,h,skinMask:skin),diff=previous==null?255.0:frameDifference(previous!,bytes);''')
s=replace(s,'final ready=quality.document&&!quality.blurred&&!awaitNewPage;','final ready=quality.document&&!quality.blurred&&!quality.possibleObstruction&&!awaitNewPage;')
s=replace(s,"!widget.document?'اضغط زر الالتقاط':!quality.document?","!widget.document?'اضغط زر الالتقاط':quality.possibleObstruction?'أبعد الإصبع أو العائق المحتمل':quality.blurred?'الصورة غير واضحة، ثبّت الهاتف':!quality.document?")
s=replace(s,"final warning=quality.blank&&!widget.document?'':quality.warning;","final warning=!widget.document&&quality.possibleObstruction&&!quality.blurred&&!quality.dark?'':quality.blank&&!widget.document?'':quality.warning;")
# Batch dismissal must not silently discard captured pages.
s=replace(s,"return Scaffold(appBar:AppBar(title:Text(widget.title),","return PopScope(canPop:captures.isEmpty||capturing,onPopInvokedWithResult:(didPop,result)async{if(didPop||capturing||captures.isEmpty)return;final discard=await showDialog<bool>(context:context,builder:(ctx)=>AlertDialog(title:const Text('إلغاء الدفعة؟'),content:Text('ستفقد '+captures.length.toString()+' صور غير محفوظة.'),actions:[TextButton(onPressed:()=>Navigator.pop(ctx,false),child:const Text('متابعة التصوير')),FilledButton(onPressed:()=>Navigator.pop(ctx,true),child:const Text('إلغاء الدفعة'))]));if(discard==true&&mounted){setState(()=>captures.clear());Navigator.pop(context);}} ,child:Scaffold(appBar:AppBar(title:Text(widget.title),")
s=replace(s,"    ])));\n  }\n}\nclass _ScanGuide","    ]))));\n  }\n}\nclass _ScanGuide")
write('lib/scanner.dart',s)

s=(root/'lib/editor.dart').read_text()
s=replace(s,"import 'engine.dart';","import 'engine.dart';\nimport 'scan_quality.dart';")
s=replace(s,'List<double>? dragBase;Offset? dragOrigin;','''List<double>? dragBase;Offset? dragOrigin;
  double cropZoom=1,zoomStart=1,scaleBaseline=1;
  Offset cropOffset=Offset.zero,zoomAnchor=Offset.zero;
  bool pinchActive=false;
  Offset imagePoint(Offset p)=>(p-cropOffset)/cropZoom;
  void resetCropZoom(){setState((){cropZoom=1;cropOffset=Offset.zero;});}
  void scaleStart(ScaleStartDetails d,Size s){
    pinchActive=false;
    if(d.pointerCount<=1)start(DragStartDetails(localPosition:imagePoint(d.localFocalPoint)),s);
  }
  void scaleUpdate(ScaleUpdateDetails d,Size s){
    if(d.pointerCount>=2){
      if(!pinchActive){
        final original=dragBase;
        if(original!=null&&!listEquals(original,spec.quad)){spec=spec.copy(quad:original);if(thumb!=null)live.submit(spec);}
        dragBase=null;dragOrigin=null;cursor=null;handle=-2;
        pinchActive=true;zoomStart=cropZoom;scaleBaseline=d.scale;zoomAnchor=imagePoint(d.localFocalPoint);
      }
      final next=(zoomStart*d.scale/math.max(.01,scaleBaseline)).clamp(1.0,5.0).toDouble();
      final viewport=Size(s.width+44,s.height+44);
      final requested=d.localFocalPoint-zoomAnchor*next;
      setState((){
        cropZoom=next;
        cropOffset=Offset(requested.dx.clamp(viewport.width*(1-next),0.0).toDouble(),requested.dy.clamp(viewport.height*(1-next),0.0).toDouble());
      });
      return;
    }
    if(!pinchActive)update(DragUpdateDetails(localPosition:imagePoint(d.localFocalPoint),globalPosition:d.focalPoint),s);
  }
  void scaleEnd(ScaleEndDetails d){endDrag();pinchActive=false;}
  Future<void> detectTextDirection()async{
    if(busy||thumb==null)return;
    setState(()=>busy=true);
    try{
      final cropped=await compute(processImage,ProcessRequest(thumb!,EditSpec(quad:spec.quad,angle:spec.angle)));
      final axis=await compute(estimateTextAxis,cropped);
      if(!mounted)return;
      setState(()=>busy=false);
      if(axis.sideways==null){setState(()=>previewError='لم يظهر اتجاه موثوق للنص؛ اضبط الدوران يدوياً.');return;}
      if(axis.sideways==false){setState(()=>previewError='سطور النص أفقية. راجع اتجاه أعلى الصفحة؛ لا يمكن تأكيد ١٨٠ درجة آلياً.');return;}
      final choice=await showDialog<int>(context:context,builder:(ctx)=>AlertDialog(title:const Text('النص جانبي'),content:const Text('تم تقدير محور السطور محلياً. اختر اتجاه التدوير بعد مراجعة الصفحة؛ لا يمكن تمييز اليمين واليسار بثقة من توزيع السطور وحده.'),actions:[TextButton(onPressed:()=>Navigator.pop(ctx),child:const Text('إلغاء')),TextButton(onPressed:()=>Navigator.pop(ctx,-90),child:const Text('يسار ٩٠°')),FilledButton(onPressed:()=>Navigator.pop(ctx,90),child:const Text('يمين ٩٠°'))]));
      if(mounted&&choice!=null)changeSpec(()=>spec=spec.copy(angle:(spec.angle+choice)%360));
    }catch(e){if(mounted)setState(()=>previewError='تعذر تقدير اتجاه النص: $e');}
    finally{if(mounted)setState(()=>busy=false);}
  }''')
s=replace(s,'setState(()=>viewTurns=0);\n    if(!widget.adjustOnly)manual();','setState((){viewTurns=0;cropZoom=1;cropOffset=Offset.zero;});\n    if(!widget.adjustOnly)manual();')
s=replace(s,'preview=null;showPreview=false;viewTurns=0;','preview=null;showPreview=false;viewTurns=0;cropZoom=1;cropOffset=Offset.zero;')
s=replace(s,'onPanStart:busy||widget.adjustOnly?null:(d)=>start(d,s),onPanUpdate:busy||widget.adjustOnly?null:(d)=>update(d,s),onPanEnd:(_)=>endDrag(),onPanCancel:endDrag,onDoubleTap:busy||widget.adjustOnly?null:()=>render(finish:true),child:Padding(padding:const EdgeInsets.all(22),child:CustomPaint(painter:CropPainter(img,spec.quad,widget.previous,lensEnabled?cursor:null)))','onScaleStart:busy||widget.adjustOnly?null:(d)=>scaleStart(d,s),onScaleUpdate:busy||widget.adjustOnly?null:(d)=>scaleUpdate(d,s),onScaleEnd:busy||widget.adjustOnly?null:scaleEnd,onDoubleTap:busy||widget.adjustOnly?null:resetCropZoom,child:ClipRect(child:Transform(transform:Matrix4.identity()..translateByDouble(cropOffset.dx,cropOffset.dy,0,1)..scaleByDouble(cropZoom,cropZoom,1,1),alignment:Alignment.topLeft,transformHitTests:false,child:Padding(padding:const EdgeInsets.all(22),child:CustomPaint(painter:CropPainter(img,spec.quad,widget.previous,lensEnabled?cursor:null)))))')
s=replace(s,"'اسحب الزوايا أو منتصف الحواف لضبط حدود المستند'","'اسحب الحدود بإصبع واحد · قرّب بإصبعين · نقرتان لإعادة الحجم'")
s=replace(s,"List<Widget> advancedTools(BuildContext context)=>[if(!widget.adjustOnly)ratioTools(),profileTools(),","List<Widget> advancedTools(BuildContext context)=>[if(!widget.adjustOnly)ratioTools(),profileTools(),OutlinedButton.icon(onPressed:busy||thumb==null?null:detectTextDirection,icon:const Icon(Icons.screen_rotation_outlined),label:const Text('اكتشاف اتجاه سطور النص')),")
write('lib/editor.dart',s)

# Reproduce the original navigation and add tests for the new path without removing assertions.
s=(root/'test/studio_flow_test.dart').read_text()
s=replace(s,"await tester.scrollUntilVisible(find.text('القوالب'),200);await tester.tap(find.text('القوالب'));","await tester.scrollUntilVisible(find.text('القوالب'),200);await tester.ensureVisible(find.text('القوالب'));await tester.pumpAndSettle();await tester.tap(find.text('القوالب'));")
s=replace(s,"  testWidgets('Template grid has full page and actual dimensions'","""  testWidgets('Identity studio opens its actual configuration dialog',(tester)async{
    await tester.binding.setSurfaceSize(const Size(390,844));addTearDown(()=>tester.binding.setSurfaceSize(null));
    await tester.pumpWidget(app(MemoryVault(),Brightness.dark));await tester.pumpAndSettle();
    final entry=find.text('استوديو المستمسكات');await tester.scrollUntilVisible(entry,180);await tester.ensureVisible(entry);await tester.pumpAndSettle();
    await tester.tap(entry);await tester.pump();await tester.pump(const Duration(milliseconds:400));
    expect(find.text('نوع المستمسك'),findsOneWidget);expect(find.text('تصوير الوجهين'),findsOneWidget);expect(find.text('بدء المشروع'),findsOneWidget);
    await tester.tap(find.text('إلغاء'));await tester.pump();await tester.pump(const Duration(milliseconds:400));await tester.pumpAndSettle();expect(tester.takeException(),isNull);
    await tester.pumpWidget(const SizedBox.shrink());
  });
  testWidgets('Template grid has full page and actual dimensions'""")
write('test/studio_flow_test.dart',s)

write('test/studio_completion_test.dart','''import 'dart:typed_data';
import 'package:flutter_test/flutter_test.dart';
import 'package:image/image.dart' as im;
import 'package:taba/scan_quality.dart';
void main(){
  test('page edge obstruction warns but ordinary text rows do not',(){
    const w=60,h=60;final p=Uint8List(w*h)..fillRange(0,w*h,35);
    for(var y=5;y<55;y++){for(var x=5;x<55;x++){p[y*w+x]=240;}}
    for(var y=15;y<48;y+=8){for(var x=13;x<46;x++){p[y*w+x]=45;}}
    expect(possiblePageObstruction(p,w,h),isFalse);
    final skin=Uint8List(w*h);
    for(var y=22;y<38;y++){for(var x=5;x<17;x++){p[y*w+x]=125;skin[y*w+x]=1;}}
    expect(possiblePageObstruction(p,w,h,skinMask:skin),isTrue);
    expect(assessLuma(p,w,h,skinMask:skin).possibleObstruction,isTrue);
  });
  test('axis estimation separates rows and rotated columns and rejects blank pages',(){
    final paper=im.Image(width:240,height:300,numChannels:3);
    im.fill(paper,color:im.ColorRgb8(245,245,245));
    expect(estimateTextAxis(im.encodeJpg(paper)).sideways,isNull);
    for(var y=35;y<260;y+=18){for(var x=25;x<215;x+=8){for(var dy=0;dy<3;dy++){for(var dx=0;dx<5;dx++){paper.setPixelRgb(x+dx,y+dy,20,20,20);}}}}
    expect(estimateTextAxis(im.encodeJpg(paper)).sideways,isFalse);
    expect(estimateTextAxis(im.encodeJpg(im.copyRotate(paper,angle:90))).sideways,isTrue);
  });
}
''')
s=(root/'pubspec.yaml').read_text()
s=replace(s,'version: 2.1.0-dev.2+13','version: 2.1.0-dev.3+14')
write('pubspec.yaml',s)
