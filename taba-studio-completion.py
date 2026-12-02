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
