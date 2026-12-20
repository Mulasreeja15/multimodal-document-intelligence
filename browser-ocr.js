let worker
const runOCR=async()=>{
 const upload=q('#upload'),file=upload.files[0],button=q('#read'),status=q('#status')
 upload.disabled=button.disabled=q('#filter').disabled=true
 mark.hidden=true;active=null;save.disabled=true;q('#matches').replaceChildren()
 try{
  status.textContent='Opening image…'
  if(file&&(file.size>8000000||!['image/jpeg','image/png'].includes(file.type)))throw Error('Choose a PNG or JPEG under 8 MB.')
  const source=file?URL.createObjectURL(file):'/sample.png'
  const image=new Image()
  image.src=source
  await image.decode()
  if(image.width*image.height>16000000)throw Error('Choose a smaller image, up to 16 megapixels.')
  status.textContent='Starting local OCR…'
  worker??=await Tesseract.createWorker('eng',1,{workerPath:location.origin+'/worker.min.js',corePath:location.origin+'/tesseract-core-lstm.wasm.js',langPath:location.origin,logger:event=>{if(event.status==='recognizing text')status.textContent='Reading lines · '+Math.round(event.progress*100)+'%'}})
  const {data}=await worker.recognize(image)
  const lines=data.lines.map(l=>{const {x0,y0,x1,y1}=l.bbox;return {text:l.text.trim(),box:[100*x0/image.width,100*y0/image.height,100*(x1-x0)/image.width,100*(y1-y0)/image.height]}})
  if(pages[0].image.startsWith('blob:'))URL.revokeObjectURL(pages[0].image)
  pages[0]={image:source,lines}
  q('#filter').value=''
  show()
  if(!lines.length)status.textContent='No text found. Try a sharper image.'
 }catch(error){status.textContent='Could not read image. Try a clear English PNG or JPEG under 8 MB and 16 megapixels.'}
 finally{upload.disabled=button.disabled=q('#filter').disabled=false}
}
q('#read').onclick=runOCR
