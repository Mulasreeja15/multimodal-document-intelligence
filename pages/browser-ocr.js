async function firstPage(file){
 const pdf=await import('./web-assets/pdf.min.mjs')
 pdf.GlobalWorkerOptions.workerSrc=new URL('./web-assets/pdf.worker.min.mjs',location.href).href
 const doc=await pdf.getDocument({data:await file.arrayBuffer(),isEvalSupported:false}).promise
 try{
  const page=await doc.getPage(1),natural=page.getViewport({scale:1})
  const viewport=page.getViewport({scale:Math.min(2,2400/Math.max(natural.width,natural.height))})
  const canvas=document.createElement('canvas')
  canvas.width=Math.ceil(viewport.width);canvas.height=Math.ceil(viewport.height)
  await page.render({canvas,canvasContext:canvas.getContext('2d'),viewport}).promise
  return canvas.toDataURL()
 }finally{await doc.destroy()}
}

function verify(lines){
 const parts=[/^sub\s*total$/i,/^(sales )?tax$/i,/^(grand total|total( due)?|amount due)$/i]
 const amounts=parts.map(pattern=>{
  const hits=lines.map(l=>[l,l.text.match(/^(.+?)\s*:?\s+\$?([\d,]+\.\d{2})$/)])
   .filter(([l,m])=>m&&pattern.test(m[1].trim()))
  if(hits.length!==1)return null
  const [line,m]=hits[0]
  if(!/^(?:\d{1,9}|\d{1,3}(?:,\d{3}){1,2})\.\d{2}$/.test(m[2]))return null
  return {cents:Number(m[2].replace(/[,.]/g,'')),low:line.confidence<85}
 })
 if(amounts.includes(null))return 'Manual review · Check for missing or repeated amounts.'
 const [s,t,g]=amounts.map(a=>a.cents)
 const ok=Math.abs(s+t-g)<=1&&!amounts.some(a=>a.low)
 return (ok?'Amounts reconcile':'Manual review')+' · Subtotal '+(s/100).toFixed(2)+' · Tax '+(t/100).toFixed(2)+' · Total '+(g/100).toFixed(2)
}
let worker
const runOCR=async()=>{
 const upload=q('#upload'),file=upload.files[0],button=q('#read'),status=q('#status')
 upload.disabled=button.disabled=q('#filter').disabled=true
 q('#invoice').textContent='';mark.hidden=true;active=null;save.disabled=true;q('#matches').replaceChildren()
 try{
  status.textContent='Opening image…'
  if(file&&(file.size>8000000||!['image/jpeg','application/pdf','image/png'].includes(file.type)))throw Error('Choose a PDF, PNG or JPEG under 8 MB.')
  const source=file?.type==='application/pdf'?await firstPage(file):file?URL.createObjectURL(file):await firstPage(await (await fetch('./sample.pdf')).blob())
  const image=new Image()
  image.src=source
  await image.decode()
  if(image.width*image.height>16000000)throw Error('Choose a smaller image, up to 16 megapixels.')
  status.textContent='Starting local OCR…'
  worker??=await Tesseract.createWorker('eng',1,{workerPath:new URL('./web-assets/worker.min.js',location.href).href,corePath:new URL('./web-assets/',location.href).href,langPath:new URL('./web-assets/',location.href).href,logger:event=>{if(event.status==='recognizing text')status.textContent='Reading lines · '+Math.round(event.progress*100)+'%'}})
  const {data}=await worker.recognize(image)
  const lines=data.lines.map(l=>{const {x0,y0,x1,y1}=l.bbox;return {confidence:l.confidence,text:l.text.trim(),box:[100*x0/image.width,100*y0/image.height,100*(x1-x0)/image.width,100*(y1-y0)/image.height]}})
  if(pages[0].image.startsWith('blob:'))URL.revokeObjectURL(pages[0].image)
  pages[0]={image:source,lines}
  q('#filter').value=''
  show()
  q('#invoice').textContent=verify(lines)
  if(!lines.length)status.textContent='No text found. Try a sharper image.'
 }catch(error){console.error(error);status.textContent='Could not read image. Try a clear English PDF, PNG or JPEG under 8 MB and 16 megapixels.'}
 finally{upload.disabled=button.disabled=q('#filter').disabled=false}
}
q('#read').onclick=runOCR

q('#invoice').textContent=verify(pages[0].lines)
