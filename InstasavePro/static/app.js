try{localStorage.removeItem('instasavepro-language')}catch{}
const menu=document.getElementById('menuBtn'),nav=document.getElementById('navLinks');if(menu&&nav)menu.addEventListener('click',()=>{const open=nav.classList.toggle('open');menu.setAttribute('aria-expanded',String(open))});document.querySelectorAll('.tab').forEach(tab=>tab.addEventListener('click',()=>{document.querySelectorAll('.tab').forEach(t=>t.classList.remove('active'));tab.classList.add('active')}));const form=document.getElementById('downloadForm');
if(form){
  const input=document.getElementById('mediaUrl');
  const status=document.getElementById('status');
  const btn=document.getElementById('downloadBtn');
  const clearBtn=document.getElementById('clearBtn');
  const initialStatus=status?.textContent||'Paste a public Instagram video URL to get started.';
  const defaultLabel=btn?.dataset.defaultLabel||btn?.textContent||'⬇ Download';

  if(clearBtn){
    clearBtn.addEventListener('click',()=>{
      form.reset();
      if(status){status.classList.remove('error');status.textContent=initialStatus;}
      if(btn){btn.disabled=false;btn.textContent=defaultLabel;}
      input?.focus();
    });
  }

  const prog=document.createElement('div');prog.className='dl-progress';prog.hidden=true;
  prog.innerHTML='<div class="dl-row"><span id="dlStage" aria-live="polite"></span><b id="dlPct"></b></div><div class="dl-track" role="progressbar" aria-valuemin="0" aria-valuemax="100"><div class="dl-bar" id="dlBar"></div></div>';
  (status||form).insertAdjacentElement(status?'beforebegin':'beforeend',prog);
  const stage=prog.querySelector('#dlStage'),pct=prog.querySelector('#dlPct'),bar=prog.querySelector('#dlBar'),track=prog.querySelector('.dl-track');
  const mb=n=>(n/1048576).toFixed(1)+' MB';
  const show=(text,p)=>{prog.hidden=false;stage.textContent=text;if(p==null){track.classList.add('busy');bar.style.width='';pct.textContent='';track.removeAttribute('aria-valuenow');}else{track.classList.remove('busy');const v=Math.max(0,Math.min(100,Math.round(p)));bar.style.width=v+'%';pct.textContent=v+'%';track.setAttribute('aria-valuenow',v);}};
  form.addEventListener('submit',async e=>{
    e.preventDefault();
    const url=input?.value.trim()||'';
    if(!url)return;
    if(status){status.classList.remove('error');status.textContent='';}
    if(btn){btn.disabled=true;btn.textContent='Processing…';}
    const t0=Date.now();show('Processing your link… 0s',null);
    const timer=setInterval(()=>{if(track.classList.contains('busy'))stage.textContent='Processing your link… '+Math.floor((Date.now()-t0)/1000)+'s'},1000);
    const xhr=new XMLHttpRequest();
    xhr.open('POST','/api/download');xhr.responseType='blob';xhr.setRequestHeader('Content-Type','application/json');
    const finish=()=>{clearInterval(timer);if(btn){btn.disabled=false;btn.textContent=defaultLabel;}};
    const fail=msg=>{finish();prog.hidden=true;if(status){status.classList.add('error');status.textContent=msg||'Download failed. Try another public link.';}};
    xhr.onreadystatechange=()=>{if(xhr.readyState===2&&xhr.status===200)show('Downloading… 0%',0)};
    xhr.onprogress=ev=>{if(xhr.status!==200)return;if(ev.lengthComputable&&ev.total)show('Downloading… '+mb(ev.loaded)+' of '+mb(ev.total),ev.loaded/ev.total*100);else show('Downloading… '+mb(ev.loaded),null)};
    xhr.onerror=()=>fail('Network error. Check your connection and try again.');
    xhr.ontimeout=()=>fail('The request took too long. Please try again.');
    xhr.onload=async()=>{
      if(xhr.status!==200){let m='Unable to download this link.';try{m=JSON.parse(await xhr.response.text()).detail||m}catch{}return fail(m);}
      show('Saving file…',100);
      const disposition=xhr.getResponseHeader('content-disposition')||'';
      const match=disposition.match(/filename\*?=(?:UTF-8''|")?([^;"]+)/i);
      const filename=match?decodeURIComponent(match[1].replace(/"/g,'')):'instasave-download';
      const link=document.createElement('a'),href=URL.createObjectURL(xhr.response);
      link.href=href;link.download=filename;document.body.appendChild(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(href),30000);
      finish();show('Done ✓ Check your Downloads folder.',100);
    };
    xhr.send(JSON.stringify({url}));
  });
}
