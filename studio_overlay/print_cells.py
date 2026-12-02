"""Integrate opt-in image placement into the existing native report exporters."""
from pathlib import Path
import sys
import zlib

root = Path(sys.argv[1]).resolve()
checks = {
    'lib/print_template.dart': 0x3a586da7,
    'lib/print_template_page.dart': 0x20358c1a,
    'lib/advanced_forms_export.dart': 0x47b77861,
    'test/media_and_direct_actions_test.dart': 0xa92873f5,
}
files = {}
for name, crc in checks.items():
    raw = (root / name).read_bytes()
    if zlib.crc32(raw) != crc:
        raise SystemExit('Unexpected report baseline: ' + name)
    files[name] = raw.decode('utf-8')

def replace(name, before, after):
    s = files[name]
    if s.count(before) != 1:
        raise SystemExit('Missing or ambiguous report anchor: ' + before[:100])
    files[name] = s.replace(before, after, 1)

p = 'lib/print_template.dart'
replace(p, "'imageSize':72,'columns':", "'imageSize':72,'imagePlacement':'appendix','columns':")
replace(p, "    final ids=(page['fields'] as List)", """    if(!['appendix','cell'].contains(t['imagePlacement']))throw const FormatException('موضع الصور غير صالح');
    final ids=(page['fields'] as List)""")
p = 'lib/print_template_page.dart'
replace(p, "number('imageSize','الحجم الأقصى للصورة (نقطة)'),", """number('imageSize','الحجم الأقصى للصورة (نقطة)'),
DropdownButtonFormField<String>(initialValue:t['imagePlacement'] as String,
decoration:const InputDecoration(labelText:'موضع الصور في التقرير'),
items:const [DropdownMenuItem(value:'appendix',child:Text('ملحق بعد الجدول')),
DropdownMenuItem(value:'cell',child:Text('داخل خلايا السجلات'))],
onChanged:(v){if(v!=null)setState(()=>t['imagePlacement']=v);}),
const Text('في وضع الخلايا تُعرض الصورة داخل العمود الخاص بها. في Excel تظهر الصورة بدلاً من اسمها لتجنب التداخل. تبقى الملفات الأصلية ضمن حزمة المرفقات.'),""")
p = 'lib/advanced_forms_export.dart'
replace(p, "import 'dart:typed_data';", "import 'dart:typed_data';\nimport 'dart:math' as math;")
replace(p, "    final body=StringBuffer();body.write(para", """    final inline=t['imagePlacement']=='cell';
    final byCell={for(var i=0;i<pics.length;i++)(pics[i].media.row,pics[i].media.column):i};
    final body=StringBuffer();body.write(para""")
# Reuse the original tested DrawingML markup, relationship IDs and image files.
s = files[p]
gallery = next(line for line in s.splitlines() if "if(pics.isNotEmpty){body.write(para('الصور والمرفقات المصورة'" in line)
start = gallery.index("body.write('<w:p>")
end = gallery.rindex(");}}")
drawing = gallery[start + len("body.write("):end]
if not drawing.startswith("'<w:p>") or not drawing.endswith("</w:p>'"):
    raise SystemExit('Unexpected original Word image drawing')
helper = """    String wordImage(int i,double limit){
      final item=pics[i],n=i+2;
      final fit=item.media.fit(limit),cx=(fit.$1*12700).round(),cy=(fit.$2*12700).round();
      mediaFiles['word/media/image$n.png']=item.png;
      imageRels.write('<Relationship Id="rId$n" Type="$_office/image" Target="media/image$n.png"/>');
      return """ + drawing + """;
    }
"""
replace(p, "    final inline=t['imagePlacement']=='cell';\n    final byCell=", helper+"    final inline=t['imagePlacement']=='cell';\n    final byCell=")
replace(p, "${para(rows[i][j],head:i==0)}</w:tc>", "${para(rows[i][j],head:i==0)}${inline&&byCell.containsKey((i,j))?wordImage(byCell[(i,j)]!,math.min((t['imageSize'] as int).toDouble(),math.max(8.0,cols[j]/20-2*(t['padding'] as int)))):''}</w:tc>")
replace(p, gallery, """    if(!inline&&pics.isNotEmpty){body.write(para('الصور والمرفقات المصورة',title:true));
      for(var i=0;i<pics.length;i++){body.write(para(caption(pics[i].media)));body.write(wordImage(i,(t['imageSize'] as int).toDouble()));}
    }""")
# Excel anchors use the source record and column, reserving the row height.
replace(p, "    final data=StringBuffer();for(var i=0;i<rows.length;i++){", """    final inline=t['imagePlacement']=='cell';
    final byCell={for(final item in pics)(item.media.row+header,item.media.column):item.media};
    (double,double) cellFit(ReportMedia m)=>m.fit(math.min((t['imageSize'] as int).toDouble(),math.max(8.0,widths[m.column]*30.0-6)));
    final heights=<int,double>{};
    if(inline){for(final item in pics){final r=item.media.row+header;heights[r]=math.max(heights[r]??0.0,cellFit(item.media).$2+6);}}
    final data=StringBuffer();for(var i=0;i<rows.length;i++){""")
replace(p, "${i<header?(t['headingSize'] as int)+8:t['rowHeight']}", "${i<header?(t['headingSize'] as int)+8:math.max((t['rowHeight'] as int).toDouble(),heights[i]??0.0)}")
replace(p, "${xml(rows[i][j])}", "${xml(inline&&byCell.containsKey((i,j))?'':rows[i][j])}")
replace(p, "imageRow=captionRow+1;final fit=item.media.fit((t['imageSize'] as int).toDouble())", "imageRow=inline?item.media.row+header+1:captionRow+1;final fit=inline?cellFit(item.media):item.media.fit((t['imageSize'] as int).toDouble())")
replace(p, "data.write('<row r=\"$captionRow\"", "if(!inline)data.write('<row r=\"$captionRow\"")
replace(p, "<xdr:col>0</xdr:col>", "<xdr:col>${inline?item.media.column:0}</xdr:col>")
# PDF cells use the source row/column and fit within the printable column.
replace(p, "    final align=switch(t['alignment'])", """    final inline=t['imagePlacement']=='cell';
    final byCell={for(final item in pics)(item.media.row,item.media.column):item};
    final usable=(p['landscape']==true?format.landscape:format).width-2*n('margin');
    final weight=widths.fold<int>(0,(a,b)=>a+b);
    pw.Widget cell(int i,int j){
      final item=inline?byCell[(i,j)]:null;
      final text=pw.Text(rows[i][j],textAlign:align,style:pw.TextStyle(fontSize:n('fontSize'),color:c(i==0?'headerText':'bodyColor')));
      if(item==null)return text;
      final fit=item.media.fit(math.min(n('imageSize'),math.max(8.0,usable*widths[j]/weight-2*n('padding')-2*n('borderWidth'))));
      return pw.Column(crossAxisAlignment:pw.CrossAxisAlignment.stretch,children:[text,pw.SizedBox(height:3),
        pw.Center(child:pw.Image(pw.MemoryImage(item.png),width:fit.$1,height:fit.$2,fit:pw.BoxFit.contain))]);
    }
    final align=switch(t['alignment'])""")
# Declare alignment before local cell builder (Dart does not allow forward local references).
s = files[p]
a = s.index("    final align=switch(t['alignment'])")
b = s.index("\n",a)
align_line = s[a:b]
s = s[:a]+s[b+1:]
a = s.index("    pw.Widget cell(int i,int j)")
files[p] = s[:a]+align_line+"\n"+s[a:]
replace(p, "for(final v in rows[i])pw.Container(constraints:pw.BoxConstraints(minHeight:n('rowHeight')),padding:pw.EdgeInsets.all(n('padding')),child:pw.Text(v,textAlign:align,style:pw.TextStyle(fontSize:n('fontSize'),color:c(i==0?'headerText':'bodyColor'))))", "for(var j=0;j<rows[i].length;j++)pw.Container(constraints:pw.BoxConstraints(minHeight:n('rowHeight')),padding:pw.EdgeInsets.all(n('padding')),child:cell(i,j))")
replace(p, "if(pics.isNotEmpty)...[pw.SizedBox", "if(!inline&&pics.isNotEmpty)...[pw.SizedBox")
p = 'test/media_and_direct_actions_test.dart'
replace(p, " test('old profiles do not embed images silently'", """ test('cell placement embeds media in the matching record in Word and Excel',()async{
 final p=mediaPage();(p['printTemplate'] as Map)['imagePlacement']='cell';
 AdvancedForms.validatePage(p);
 final word=ZipDecoder().decodeBytes(AdvancedFormsExport.word(p));
 final doc=XmlDocument.parse(utf8.decode(word.files.firstWhere((f)=>f.name=='word/document.xml').content as List<int>));
 final table=doc.descendants.whereType<XmlElement>().singleWhere((e)=>e.name.local=='tbl');
 expect(table.descendants.whereType<XmlElement>().where((e)=>e.name.local=='drawing').length,1);
 final excel=ZipDecoder().decodeBytes(AdvancedFormsExport.excel(p));
 final draw=XmlDocument.parse(utf8.decode(excel.files.firstWhere((f)=>f.name=='xl/drawings/drawing1.xml').content as List<int>));
 expect(draw.descendants.whereType<XmlElement>().singleWhere((e)=>e.name.local=='col').innerText,'0');
 expect(draw.descendants.whereType<XmlElement>().singleWhere((e)=>e.name.local=='row').innerText,'2');
 final pdf=await AdvancedFormsExport.pdf(p);
 expect(ascii.decode(pdf.take(4).toList()),'%PDF');
 (p['printTemplate'] as Map)['imagePlacement']='unknown';
 expect(()=>AdvancedForms.validatePage(p),throwsFormatException);
 });
 test('old profiles do not embed images silently'""")
for name, content in files.items():
    (root / name).write_text(content,encoding='utf-8')
print('Native report image placement integrated with original export contracts.')
