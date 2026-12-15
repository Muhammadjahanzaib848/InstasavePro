// Lightweight interface translations. Long-form SEO articles remain in their authored language.
const languageSelect=document.getElementById('languageSelect');
const translations={
 en:{nav_reels:'Reels',nav_photo:'Photo',nav_stories:'Stories',nav_carousel:'Carousel',nav_highlights:'Highlights',nav_blog:'Blog',footer_tools:'Download tools',footer_info:'Information',footer_desc:'Free tools for authorized public Instagram media. Not affiliated with Instagram or Meta.',hero_title:'Video Downloader',hero_desc:'Download public Instagram videos and Reels in a few clicks. Paste a video link below—no Instagram login or signup required.',paste_label:'Paste Instagram video URL',download_btn:'Download Video',clear_btn:'Clear',guide_eyebrow:'VIDEO DOWNLOAD GUIDE',guide_title:'Save Instagram videos in a few steps',steps_title:'How to download in 3 steps',step1_title:'Copy the Instagram link',step2_title:'Paste the link into InstasavePro',step3_title:'Download and save'},
 ur:{nav_reels:'ریلز',nav_photo:'تصاویر',nav_stories:'اسٹوریز',nav_carousel:'کیروسل',nav_highlights:'ہائی لائٹس',nav_blog:'بلاگ',footer_tools:'ڈاؤن لوڈ ٹولز',footer_info:'معلومات',footer_desc:'عوامی Instagram مواد کے لیے مفت ٹولز۔ Instagram یا Meta سے وابستہ نہیں۔',hero_title:'ویڈیو ڈاؤنلوڈر',hero_desc:'عوامی Instagram ویڈیوز اور ریلز آسانی سے ڈاؤن لوڈ کریں۔ نیچے لنک پیسٹ کریں۔',paste_label:'Instagram ویڈیو کا لنک پیسٹ کریں',download_btn:'ویڈیو ڈاؤن لوڈ کریں',clear_btn:'صاف کریں',guide_eyebrow:'ویڈیو ڈاؤن لوڈ گائیڈ',guide_title:'چند مراحل میں Instagram ویڈیوز محفوظ کریں',steps_title:'3 مراحل میں ڈاؤن لوڈ کیسے کریں',step1_title:'Instagram لنک کاپی کریں',step2_title:'لنک InstasavePro میں پیسٹ کریں',step3_title:'ڈاؤن لوڈ اور محفوظ کریں'},
 ar:{nav_reels:'ريلز',nav_photo:'الصور',nav_stories:'القصص',nav_carousel:'منشورات متعددة',nav_highlights:'أبرز القصص',nav_blog:'المدونة',footer_tools:'أدوات التنزيل',footer_info:'معلومات',footer_desc:'أدوات مجانية للمحتوى العام المصرح به على Instagram. لسنا تابعين لـ Instagram أو Meta.',hero_title:'تنزيل الفيديو',hero_desc:'نزّل فيديوهات وريلز Instagram العامة بسهولة. الصق الرابط أدناه.',paste_label:'الصق رابط فيديو Instagram',download_btn:'تنزيل الفيديو',clear_btn:'مسح',guide_eyebrow:'دليل تنزيل الفيديو',guide_title:'احفظ فيديوهات Instagram في خطوات بسيطة',steps_title:'كيفية التنزيل في 3 خطوات',step1_title:'انسخ رابط Instagram',step2_title:'الصق الرابط في InstasavePro',step3_title:'نزّل واحفظ'},
 es:{nav_reels:'Reels',nav_photo:'Fotos',nav_stories:'Historias',nav_carousel:'Carrusel',nav_highlights:'Destacados',nav_blog:'Blog',footer_tools:'Herramientas',footer_info:'Información',footer_desc:'Herramientas gratuitas para contenido público autorizado de Instagram. No afiliado a Instagram ni Meta.',hero_title:'Descargador de videos',hero_desc:'Descarga videos y Reels públicos de Instagram fácilmente. Pega el enlace abajo.',paste_label:'Pega el enlace del video de Instagram',download_btn:'Descargar video',clear_btn:'Borrar',guide_eyebrow:'GUÍA DE DESCARGA',guide_title:'Guarda videos de Instagram en unos pasos',steps_title:'Cómo descargar en 3 pasos',step1_title:'Copia el enlace de Instagram',step2_title:'Pega el enlace en InstasavePro',step3_title:'Descarga y guarda'},
 fr:{nav_reels:'Reels',nav_photo:'Photos',nav_stories:'Stories',nav_carousel:'Carrousel',nav_highlights:'À la une',nav_blog:'Blog',footer_tools:'Outils de téléchargement',footer_info:'Informations',footer_desc:'Outils gratuits pour les contenus publics Instagram autorisés. Non affilié à Instagram ou Meta.',hero_title:'Téléchargeur de vidéos',hero_desc:'Téléchargez facilement des vidéos et Reels Instagram publics. Collez le lien ci-dessous.',paste_label:'Collez le lien de la vidéo Instagram',download_btn:'Télécharger la vidéo',clear_btn:'Effacer',guide_eyebrow:'GUIDE DE TÉLÉCHARGEMENT',guide_title:'Enregistrez des vidéos Instagram en quelques étapes',steps_title:'Comment télécharger en 3 étapes',step1_title:'Copiez le lien Instagram',step2_title:'Collez le lien dans InstasavePro',step3_title:'Téléchargez et enregistrez'}
};
function setLanguage(code){const dict=translations[code]||translations.en;document.documentElement.lang=code;document.documentElement.dir=['ur','ar'].includes(code)?'rtl':'ltr';document.querySelectorAll('[data-i18n]').forEach(el=>{const key=el.dataset.i18n;if(dict[key])el.textContent=dict[key]});try{localStorage.setItem('instasavepro-language',code)}catch{}}
if(languageSelect){let saved='en';try{saved=localStorage.getItem('instasavepro-language')||'en'}catch{}if(!translations[saved])saved='en';languageSelect.value=saved;setLanguage(saved);languageSelect.addEventListener('change',()=>setLanguage(languageSelect.value));}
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

  form.addEventListener('submit',async e=>{
    e.preventDefault();
    const url=input?.value.trim()||'';
    if(!url)return;
    if(status){status.classList.remove('error');status.textContent='Checking the public Instagram link. This can take a moment…';}
    if(btn){btn.disabled=true;btn.textContent='Processing…';}
    try{
      const res=await fetch('/api/download',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({url})});
      if(!res.ok){let message='Unable to download this post.';try{message=(await res.json()).detail||message;}catch{}throw Error(message);}
      const blob=await res.blob();
      const disposition=res.headers.get('content-disposition')||'';
      const match=disposition.match(/filename\*?=(?:UTF-8''|\")?([^;\"]+)/i);
      let filename=match?decodeURIComponent(match[1].replace(/\"/g,'')):'instasave-video';
      const link=document.createElement('a'),href=URL.createObjectURL(blob);
      link.href=href;link.download=filename;document.body.appendChild(link);link.click();link.remove();
      setTimeout(()=>URL.revokeObjectURL(href),30000);
      if(status)status.textContent='Download initiated. Check your Downloads folder.';
    }catch(err){
      if(status){status.classList.add('error');status.textContent=err.message||'Download failed. Try another public video link.';}
    }finally{
      if(btn){btn.disabled=false;btn.textContent=defaultLabel;}
    }
  });
}
