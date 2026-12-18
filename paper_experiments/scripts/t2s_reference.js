ObjC.import('Foundation');
function readFile(p){
  var s = $.NSString.stringWithContentsOfFileEncodingError(p, $.NSUTF8StringEncoding, null);
  return ObjC.unwrap(s);
}
function writeFile(p, str){
  $(str).writeToFileAtomicallyEncodingError(p, true, $.NSUTF8StringEncoding, null);
}
var inp = JSON.parse(readFile('/tmp/to_conv.json'));
var out = inp.map(function(s){
  if (!s) return s;
  var ns = $(s);
  var t = ns.stringByApplyingTransformReverse('Traditional-Simplified', false);
  return ObjC.unwrap(t);
});
writeFile('/tmp/converted.json', JSON.stringify(out));
