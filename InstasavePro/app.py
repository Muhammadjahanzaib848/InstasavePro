import os, re, shutil, tempfile, uuid, threading, time, zipfile, ipaddress
from pathlib import Path
from urllib.parse import urlparse
import requests
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, HTMLResponse, PlainTextResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from starlette.background import BackgroundTask
import yt_dlp

ROOT=Path(__file__).parent
load_dotenv(ROOT/'.env')
import logging
log=logging.getLogger('uvicorn.error')
COMING_SOON={x.strip().lower() for x in os.getenv('COMING_SOON_PAGES','story,highlights').split(',') if x.strip()}  # set COMING_SOON_PAGES=none to enable every tool
IGRAM_API_KEY=os.getenv('IGRAM_API_KEY','').strip()
log.warning('IGRAM_API_KEY is %s',('set (%d chars)'%len(IGRAM_API_KEY)) if IGRAM_API_KEY else 'NOT SET')
IGRAM_API_BASE='https://api.igramapi.com'
DOMAIN=os.getenv('SITE_URL','http://localhost:8000').rstrip('/')
CONTACT=os.getenv('SUPPORT_EMAIL','zaibu1032@gmail.com').strip()  # owner's support email; SUPPORT_EMAIL env var overrides
if not CONTACT or 'example.com' in CONTACT or 'your-domain' in CONTACT:
 log.warning('SUPPORT_EMAIL is missing or still a placeholder (%r). Set SUPPORT_EMAIL to a real support email address.', CONTACT or 'not set')
 CONTACT=''  # never show a placeholder address on the site
CONTACT_TEXT=CONTACT or 'our support team'
ADS_ID=os.getenv('ADSENSE_PUBLISHER_ID','').strip()
APP_NAME='InstasavePro'
app=FastAPI(title=APP_NAME,docs_url=None,redoc_url=None)
app.mount('/static',StaticFiles(directory=ROOT/'static'),name='static')
templates=Jinja2Templates(directory=ROOT/'templates')
PAGES={
 'reels':('Instagram Reels Downloader','Download public Instagram Reels for free with InstasavePro, in HD when available. Paste the Reel link and save the video to your device. No login or sign-up required.','Download Instagram Reels','Copy a public Instagram Reel URL, paste it in the tool, and select Download. Availability depends on Instagram access and the post’s permissions.'),
 'photo':('Instagram Photo Downloader','Download public Instagram photos in full quality for free. Paste the post link and save the picture to your phone or PC. No login or sign-up required.','Download Instagram Photos','Paste a public post URL. Depending on the post type, the service attempts to find a downloadable photo or media file.'),
 'story':('Instagram Story Downloader','Download public Instagram Stories before they expire, in HD when available. Paste the Story link and save photos and videos for free. Public Stories need no Instagram login.','Download Instagram Stories','Stories can expire and may require authentication. Our service does not bypass private-account restrictions.'),
 'carousel':('Instagram Carousel Downloader','Download Instagram carousel posts online for free. Save every photo and video from a public multi-slide post, in HD when available, together in one ZIP. No login needed.','Download Instagram Carousel Posts','Copy the link to a public multi-item post, paste it below, and download the media that the source makes available. Multiple extracted items may be delivered together as a ZIP file.'),
 'highlights':('Instagram Highlights Downloader','A dedicated guide and link tool for Instagram Highlight stories. Availability depends on public access and Instagram restrictions.','Download Instagram Highlights','Open the public Highlight or its individual Story, copy a supported Instagram Story link, and paste it below. Some Highlights require authentication or are not exposed to public extractors, so downloads are not guaranteed.'),
}
ARTICLES={}  # blogs are loaded from content/articles/index.json (max MAX_ARTICLES)
MAX_ARTICLES=5

# Curated, page-specific editorial previews. Images are sourced from Unsplash and hosted on this domain;
# they are illustrative stock photography, not scraped Instagram posts.
MEDIA_CARDS = {
 'reels': [
  {'title':'Creator moments','tag':'REEL STYLE','desc':'Vertical lifestyle frames that suit short-form storytelling.','image':'/static/images/tools/instagram-reels-creator-moments.webp','alt':'Smartphone recording an Instagram Reel with camera interface and ring light'},
  {'title':'Travel highlights','tag':'REEL STYLE','desc':'A scenic, vertical-first look for travel clips.','image':'/static/images/tools/instagram-reels-travel-highlights.webp','alt':'Smartphone playing a travel Instagram Reel ready to download'},
  {'title':'Everyday creativity','tag':'REEL STYLE','desc':'A clean visual example for creator-led content.','image':'/static/images/tools/instagram-reels-everyday-creativity.webp','alt':'Smartphone on tripod filming everyday Instagram Reel content'},
 ],
 'video': [
  {'title':'Outdoor action','tag':'VIDEO','desc':'Wide-frame imagery for standard video posts.','image':'/static/images/tools/instagram-video-outdoor-action.webp','alt':'Smartphone playing an outdoor Instagram video ready to download'},
  {'title':'City stories','tag':'VIDEO','desc':'Urban scenes suited to longer visual updates.','image':'/static/images/tools/instagram-video-city-stories.webp','alt':'Smartphone playing a city Instagram video at dusk'},
  {'title':'Food in motion','tag':'VIDEO','desc':'A food and lifestyle example for video creators.','image':'/static/images/tools/instagram-video-food-in-motion.webp','alt':'Smartphone playing an Instagram cooking video in a kitchen'},
 ],
 'photo': [
  {'title':'Portrait photography','tag':'PHOTO','desc':'Single-image inspiration with a portrait crop.','image':'/static/images/tools/instagram-photo-portrait-photography.webp','alt':'Smartphone showing an Instagram portrait photo post to download'},
  {'title':'Food and detail','tag':'PHOTO','desc':'Bright editorial photography for everyday posts.','image':'/static/images/tools/instagram-photo-food-and-detail.webp','alt':'Smartphone showing an Instagram food photo post'},
  {'title':'Architecture','tag':'PHOTO','desc':'Clean lines and travel photography.','image':'/static/images/tools/instagram-photo-architecture.webp','alt':'Smartphone showing an Instagram architecture photo post'},
 ],
 'story': [
  {'title':'Daily moments','tag':'STORY','desc':'Portrait-first imagery in a mobile-friendly frame.','image':'/static/images/tools/instagram-story-daily-moments.webp','alt':'Smartphone showing an Instagram Story viewer with daily moments'},
  {'title':'Weekend escape','tag':'STORY','desc':'A vertical travel moment for story-style updates.','image':'/static/images/tools/instagram-story-weekend-escape.webp','alt':'Smartphone showing a travel Instagram Story to download'},
  {'title':'Coffee break','tag':'STORY','desc':'A simple everyday scene with a warm editorial feel.','image':'/static/images/tools/instagram-story-coffee-break.webp','alt':'Smartphone showing a coffee break Instagram Story'},
 ],
 'carousel': [
  {'title':'Travel carousel','tag':'MULTI-POST','desc':'A set of moments presented as one swipeable post.','image':'/static/images/tools/instagram-carousel-travel-carousel.webp','alt':'Smartphone showing a travel Instagram carousel post with swipe dots','mini_images':['/static/images/tools/instagram-story-weekend-escape.webp','/static/images/tools/instagram-photo-architecture.webp']},
  {'title':'Food collection','tag':'MULTI-POST','desc':'Multiple details and dishes grouped in a single post.','image':'/static/images/tools/instagram-carousel-food-collection.webp','alt':'Smartphone swiping a food Instagram carousel post','mini_images':['/static/images/tools/instagram-video-food-in-motion.webp','/static/images/tools/instagram-photo-food-and-detail.webp']},
  {'title':'City collection','tag':'MULTI-POST','desc':'A few angles from one destination in a single swipe.','image':'/static/images/tools/instagram-carousel-city-collection.webp','alt':'Smartphone showing a city Instagram carousel post','mini_images':['/static/images/tools/instagram-video-city-stories.webp','/static/images/tools/instagram-photo-architecture.webp']},
 ],
 'highlights': [
  {'title':'Travel memories','tag':'HIGHLIGHT','desc':'A vertical travel-story preview for saved moments.','image':'/static/images/tools/instagram-highlights-travel-memories.webp','alt':'Smartphone showing Instagram Highlight covers and travel highlight'},
  {'title':'Everyday stories','tag':'HIGHLIGHT','desc':'A lifestyle example for a collection of saved Stories.','image':'/static/images/tools/instagram-highlights-everyday-stories.webp','alt':'Smartphone showing everyday Instagram Highlights'},
  {'title':'Coffee moments','tag':'HIGHLIGHT','desc':'An editorial image for a daily moments Highlight.','image':'/static/images/tools/instagram-highlights-coffee-moments.webp','alt':'Smartphone showing coffee Instagram Highlight moments'},
 ],
}
ARTICLE_IMAGES = [
 '/static/images/blog/instagram-reels-length-limit-2027.webp',
 '/static/images/blog/best-instagram-bio-ideas-2027.webp',
 '/static/images/blog/instagram-growth-2026-guide.webp',
 '/static/images/blog/download-instagram-highlights-without-login.webp',
 '/static/images/blog/download-instagram-carousel-posts-online-free.webp',
]

PAGE_STEPS = {
 'reels': [('Copy a Reel URL','Open the Reel you own or have permission to save, then use Share → Copy link.'),('Paste the link','Paste the full Instagram Reel URL into the downloader above.'),('Save the file','If the public media is accessible, your browser will receive the available video file.')],
 'photo': [('Choose a photo post','Open a public single-photo post that you own or are authorized to save.'),('Copy the post link','Use Share → Copy link, then paste the complete URL.'),('Save the image','If Instagram exposes the image publicly, the available image file will download.')],
 'story': [('Copy a current Story link','Use a public Story link while the Story is still available.'),('Paste it here','Submit the complete link without adding your Instagram credentials.'),('Check availability','Stories may expire or require authentication; the tool cannot bypass those restrictions.')],
 'carousel': [('Open a carousel post','Choose a public post containing multiple photos or videos.'),('Copy one post URL','The carousel uses one post link for its media items.'),('Save available slides','If multiple items are accessible, they may be packaged into a ZIP archive.')],
 'highlights': [('Open a public Highlight','Visit the public profile and open the Highlight, if it is visible to you.'),('Copy a supported Story link','Copy an individual Story URL where Instagram provides one. A Highlight collection URL may not be extractable.'),('Try the link','Paste it above. Some Highlights are not accessible to public download tools.')],
}
PAGE_FAQS = {
 'reels': [('Can I download any Reel?','Only public Reels that the source makes accessible may work. Private, removed, or restricted Reels are not supported.'),('Will the original quality be preserved?','The file quality depends on the media stream Instagram makes available; original creator files cannot be guaranteed.'),('Do I need to sign in?','No. Never enter your Instagram password into this website.')],
 'photo': [('Can I download multiple photos?','For multi-photo posts, use the Carousel downloader. A single-photo post may return one image.'),('Are photos downloaded in full resolution?','The available image resolution depends on the source media exposed by Instagram.'),('Can I use the photo commercially?','Not unless you have the appropriate rights or permission.')],
 'story': [('Can expired Stories be recovered?','No. The tool cannot recover Stories that have expired or been removed.'),('Can I save a private account Story?','No. We do not bypass account privacy or access restrictions.'),('Do you store the Story?','Files are processed temporarily for the download response and are not intended to form a hosted media library.')],
 'carousel': [('Can I download every slide?','The tool attempts to retrieve available items, but Instagram restrictions can prevent some slides from being accessed.'),('Why is the result a ZIP?','A ZIP archive keeps multiple image and video files together in one download.'),('Can a carousel contain videos and photos?','Yes. Instagram carousel posts can combine different media types; the output depends on what is accessible.')],
 'highlights': [('Can I download an entire Highlight at once?','Not reliably. Public extraction support varies, and individual Story links may be required.'),('Why does a Highlight link fail?','Instagram may not expose Highlight media to unauthenticated tools, or the content may be restricted.'),('Can I access private Highlights?','No. This tool does not bypass private-account restrictions.')],
}



PAGE_FAQS['reels'].extend([
 ('Can I download a Reel on my iPhone or Android phone?','Yes, you can submit a supported link from a mobile browser. The save prompt and destination depend on your browser and device settings.'),
 ('Why is my Reel downloaded without sound?','The source stream made available to the extractor may not include the expected audio track. Try again later or request the original file from the creator.'),
 ('Can I download a Reel that was shared in a private account?','No. InstasavePro does not bypass private-account permissions or retrieve restricted media.')
])
PAGE_FAQS['photo'].extend([
 ('Can I download an Instagram profile picture with this page?','This page is designed for direct photo-post URLs, not profile pages. A profile URL does not identify a supported photo post.'),
 ('Will the downloaded image include Instagram filters?','The tool retrieves the media version exposed by Instagram. It does not recreate the original editing project or guarantee access to an unedited source.'),
 ('Can I save an image from a private profile?','No. Private-account restrictions are respected and cannot be bypassed by InstasavePro.')
])
PAGE_FAQS['story'].extend([
 ('Can I download a Story from a public profile?','You can try a supported link, but public profile visibility does not guarantee that the Story media is exposed to an unauthenticated extractor.'),
 ('Do Stories remain downloadable after 24 hours?','Not necessarily. Expired or removed Stories cannot be recovered by this tool. A Highlight may remain visible, but its media may still be inaccessible.'),
 ('Is my Instagram password needed?','No. Never provide your Instagram password or session credentials to this downloader.')
])
PAGE_FAQS['carousel'].extend([
 ('Do I need a separate URL for each slide?','No. Submit the direct URL of the carousel post. The extractor attempts to retrieve the items available from that post.'),
 ('How do I extract the downloaded ZIP?','Use the built-in archive feature on your device or a trusted ZIP utility, then choose Extract or Uncompress.'),
 ('Can I download a carousel from a private account?','No. The tool does not bypass private-account access controls.')
])
PAGE_FAQS['highlights'].extend([
 ('Is a Highlight URL the same as a Story URL?','Not always. A Highlight collection link may not expose a directly downloadable media URL. An individual supported Story link may work where available.'),
 ('Can I save all Stories in a Highlight?','Not reliably. Instagram may restrict access to some or all items, and complete collection extraction is not guaranteed.'),
 ('Does InstasavePro need my Instagram login?','No. InstasavePro does not ask for your Instagram username, password, or session cookies.')
])


ARTICLE_EXTRA = {}

# Expanded, page-specific editorial content for useful SEO landing pages.
PAGE_CONTENT = {
 'reels': [
  ('What is an Instagram Reel downloader?', [
   'Instagram Reels are short-form videos shared on Instagram. A Reel downloader is a utility that attempts to retrieve a media file from a supported post URL so that an authorized copy can be saved on your device.',
   'InstasavePro works with publicly accessible links when Instagram makes the media available to the extractor. It is not a way to view private profiles, recover removed posts, or bypass login and other access controls.'
  ]),
  ('How to use the Reels downloader', [
   'Open the Reel in Instagram and choose the Share option, then copy its link. Return to this page and paste the complete URL into the download box. Check that the address belongs to Instagram and points to the actual Reel rather than a profile or search page.',
   'Select Download Reels and allow the request to finish. If a file is returned, use your browser download prompt or Downloads folder to open it. On mobile, the saved file may appear in the browser downloads area or the device Files app.'
  ]),
  ('Video quality, format and device support', [
   'The available resolution and file format are determined by the media stream exposed by Instagram. InstasavePro does not promise the creator’s original camera file, a particular resolution, or an upscaling process. A lower-resolution source may produce a smaller file.',
   'You can submit a link from a desktop, tablet, or phone browser. The final save location depends on your browser and operating system. If the download opens in a new tab, use the browser menu to save the video.'
  ]),
  ('Why a Reel may not be available', [
   'A Reel can fail when its owner changes the account to private, deletes the post, limits its availability, or when Instagram temporarily blocks automated requests. Some URLs may also be incomplete or copied with extra characters.',
   'Check that the Reel is still visible to you, copy its link again, and retry later. Repeated attempts cannot make restricted media public. If the post remains unavailable, ask its creator for an authorized copy.'
  ]),
  ('Respect creators and use downloads responsibly', [
   'Public visibility does not remove copyright. Save your own content or obtain permission from the rights holder before keeping or reusing another person’s video. Credit is helpful but does not automatically grant permission.',
   'Do not use downloaded Reels to impersonate creators, harass people, misrepresent content, or publish private information. Follow applicable law and Instagram’s terms when handling saved media.'
  ]),
 ],
 'photo': [
  ('What does an Instagram photo downloader do?', [
   'An Instagram photo downloader attempts to retrieve an image attached to a publicly accessible Instagram post. It can be useful when you need an authorized local copy of your own photo or an image whose owner has given you permission to save.',
   'The tool does not unlock private accounts or remove restrictions. Instagram may expose different image sizes or formats depending on the post and current platform behavior.'
  ]),
  ('Download a single Instagram photo', [
   'Open the photo post, select Share, and copy the post link. Paste the complete URL into the downloader above. Avoid using a profile URL, hashtag page, or a link to an unrelated page because those do not identify one specific post.',
   'Choose Download Photo and wait while the public media is checked. If a file is available, save it using your browser. If the post contains several slides, use the Carousel downloader instead.'
  ]),
  ('Image resolution and file details', [
   'The saved image can only be as detailed as the source version made available to the extraction process. A downloader cannot recreate pixels that are not present in the source, and the result may not match the creator’s original uncompressed file.',
   'Check the file extension and preview the image after saving. If you need a particular print size or editing format, ask the image owner for the original asset rather than relying on a social-media copy.'
  ]),
  ('Troubleshooting photo links', [
   'If a photo does not download, confirm that the post is public and still exists. Copy the link again from Instagram, remove spaces or punctuation accidentally added before or after it, and try a current browser.',
   'Some posts may require authentication or may be temporarily unavailable to automated tools. InstasavePro does not ask for your Instagram password and cannot override those restrictions.'
  ]),
  ('Permission, privacy and image reuse', [
   'A photo being visible online does not mean it is free for commercial use, editing, or reposting. Obtain permission from the photographer or rights holder before using the image outside the purpose for which it was shared.',
   'Be especially careful with images that identify other people, children, private locations, or sensitive situations. Store saved files securely and avoid sharing them without a lawful reason and appropriate consent.'
  ]),
 ],
 'story': [
  ('How Instagram Stories work', [
   'Instagram Stories are short-lived photo and video posts. Their temporary nature means a Story may disappear or become unavailable before a downloader can process its link. A saved Story is only possible when the source remains accessible.',
   'Visibility settings still apply. A public profile does not guarantee that every Story can be retrieved by an unauthenticated tool, and private-account content remains outside this service’s scope.'
  ]),
  ('How to try the Story downloader', [
   'Open a Story that is currently visible to you and use Instagram’s sharing controls to copy its link, where that option is available. Paste the full supported URL into the form above.',
   'Submit the link and wait for the service to check availability. If Instagram exposes a downloadable media file, your browser can save it. If the Story has expired or requires a signed-in session, the request may fail.'
  ]),
  ('Story availability and expiration', [
   'Stories are designed to be temporary. Once a Story expires, is deleted, or is removed by its owner, a public downloader cannot reliably retrieve it. Highlights may preserve selected Stories on a profile, but access to Highlight media varies.',
   'Do not assume that a link will remain usable indefinitely. If you need to keep your own Story, use Instagram’s own archive or download options while the content is available.'
  ]),
  ('Common Story download problems', [
   'An invalid link, expired Story, private profile, region restriction, login wall, or temporary rate limit can prevent processing. Confirm the Story is still visible to you and copy the URL directly from the app.',
   'If it still fails, stop retrying and ask the content owner for a copy. Do not share your Instagram credentials with third-party download sites or attempt to circumvent account restrictions.'
  ]),
  ('Privacy-conscious saving', [
   'Stories can contain personal moments, faces, locations, and information shared with a limited audience. Save only material you own or have clear permission to retain, and do not redistribute it without authorization.',
   'InstasavePro is independent of Instagram and does not request your password. Users are responsible for respecting privacy, copyright, and applicable platform rules.'
  ]),
 ],
 'carousel': [
  ('What is an Instagram carousel?', [
   'A carousel is a single Instagram post containing multiple photos, videos, or a mixture of media. Viewers move between the items within the same post, while the post itself has one shareable URL.',
   'A carousel downloader attempts to retrieve the individual items that are publicly exposed for that post. The number of files returned can depend on platform access and extraction support.'
  ]),
  ('How to download carousel slides', [
   'Open the carousel post and copy its link using Instagram’s Share option. Paste that one post URL into the Carousel downloader. You do not need to copy a separate link for each slide.',
   'Submit the link and wait for the extraction attempt. When multiple items are available, the service may package them in a ZIP archive. Extract the archive on your phone or computer to view the individual files.'
  ]),
  ('Why carousel downloads may be incomplete', [
   'Instagram can limit the metadata or media streams available to automated extractors. As a result, some slides may be missing, inaccessible, or returned in a different order or quality than expected.',
   'A private, deleted, restricted, or otherwise unavailable post cannot be made accessible by this tool. If a slide is important, ask the creator to share the original file.'
  ]),
  ('Opening ZIP files on different devices', [
   'On many desktop systems, double-clicking a ZIP file opens its contents. On phones, use the built-in Files app or another trusted archive utility and choose Extract or Uncompress.',
   'After extraction, review the filenames and preview the images and videos. Keep the original ZIP until you have confirmed that the files you need were extracted successfully.'
  ]),
  ('Carousel reuse and copyright', [
   'Each slide may have its own creator, rights holder, or privacy considerations. Downloading a carousel for personal reference does not automatically grant permission to repost, edit, publish, or use its items commercially.',
   'Obtain authorization before reusing media and avoid distributing content that exposes someone’s personal information or violates their expectations of privacy.'
  ]),
 ],
 'highlights': [
  ('What are Instagram Highlights?', [
   'Highlights are collections of selected Stories displayed on an Instagram profile. They allow an account owner to keep chosen Story content visible beyond the usual Story period, subject to account and audience settings.',
   'A Highlight is not always exposed as a simple downloadable media URL. Public visibility in the Instagram app does not guarantee that a third-party extractor can retrieve every item.'
  ]),
  ('How to try downloading a Highlight', [
   'Open a Highlight on a profile that is publicly accessible to you. Where Instagram provides a supported individual Story link, copy that link and paste it into the downloader above.',
   'A collection or profile URL may not identify an extractable media file. If the submitted link cannot be processed, ask the profile owner to share the original Story or video.'
  ]),
  ('Why Highlight links can fail', [
   'Highlight extraction may fail because Instagram requires a signed-in session, changes its page structure, limits automated access, or does not expose the individual media stream. Some content may also have been removed or restricted.',
   'InstasavePro does not bypass private-account settings or ask users for Instagram credentials. A failed request does not mean the Highlight is corrupted; it may simply be unavailable to this public tool.'
  ]),
  ('Saving your own Highlight content', [
   'If you manage the account, the most reliable route is to use Instagram’s own archive or account download features where available. Keeping original files separately is also a useful way to preserve content you created.',
   'For someone else’s Highlight, obtain permission before saving or reusing it. Respect the owner’s audience settings and the privacy of people shown in the media.'
  ]),
  ('Safe and responsible Highlight downloads', [
   'Highlights can contain personal photos, event details, location clues, and other information. Do not assume that content is free to distribute simply because a profile is public.',
   'Use this service only for media you own or are authorized to save. Never enter your Instagram password into an unrelated downloader.'
  ]),
 ],
}
# Coming-soon variants: same explanatory guide text, reworded so it never tells
# visitors to use a form that is not on the page yet.
SOON_EXPLANATION={
 'story':'Stories can expire and may require authentication. Our service does not bypass private-account restrictions. This downloader is being upgraded and will be available soon.',
 'highlights':'Highlights are collections of Stories kept on a profile. Some Highlights require authentication or are not exposed to public extractors, so downloads are not guaranteed. This downloader is being upgraded and will be available soon.',
}
SOON_CONTENT={
 'story':[
  ('How Instagram Stories work',[
   'Instagram Stories are short-lived photo and video posts. Their temporary nature means a Story may disappear or become unavailable before a downloader can process its link. A saved Story is only possible when the source remains accessible.',
   'Visibility settings still apply. A public profile does not guarantee that every Story can be retrieved by an unauthenticated tool, and private-account content remains outside this service’s scope.']),
  ('How the Story downloader will work',[
   'When this tool launches, you will open a Story that is currently visible to you, use Instagram’s sharing controls to copy its link where that option is available, and submit the full supported URL on this page.',
   'The service will then check availability. If Instagram exposes a downloadable media file, your browser can save it. If the Story has expired or requires a signed-in session, the request may fail.']),
  ('Story availability and expiration',[
   'Stories are designed to be temporary. Once a Story expires, is deleted, or is removed by its owner, a public downloader cannot reliably retrieve it. Highlights may preserve selected Stories on a profile, but access to Highlight media varies.',
   'Do not assume that a link will remain usable indefinitely. If you need to keep your own Story, use Instagram’s own archive or download options while the content is available.']),
  ('Common Story download problems',[
   'An invalid link, expired Story, private profile, region restriction, login wall, or temporary rate limit can prevent processing. Confirm the Story is still visible to you and copy the URL directly from the app.',
   'If a Story cannot be retrieved, ask the content owner for a copy. Do not share your Instagram credentials with third-party download sites or attempt to circumvent account restrictions.']),
  ('Privacy-conscious saving',[
   'Stories can contain personal moments, faces, locations, and information shared with a limited audience. Save only material you own or have clear permission to retain, and do not redistribute it without authorization.',
   'InstasavePro is independent of Instagram and does not request your password. Users are responsible for respecting privacy, copyright, and applicable platform rules.'])],
 'highlights':[
  ('What are Instagram Highlights?',[
   'Highlights are collections of selected Stories displayed on an Instagram profile. They allow an account owner to keep chosen Story content visible beyond the usual Story period, subject to account and audience settings.',
   'A Highlight is not always exposed as a simple downloadable media URL. Public visibility in the Instagram app does not guarantee that a third-party extractor can retrieve every item.']),
  ('How the Highlights downloader will work',[
   'When this tool launches, you will open a Highlight on a profile that is publicly accessible to you and, where Instagram provides a supported individual Story link, submit that link on this page.',
   'A collection or profile URL may not identify an extractable media file. If a link cannot be processed, ask the profile owner to share the original Story or video.']),
  ('Why Highlight links can fail',[
   'Highlight extraction may fail because Instagram requires a signed-in session, changes its page structure, limits automated access, or does not expose the individual media stream. Some content may also have been removed or restricted.',
   'InstasavePro does not bypass private-account settings or ask users for Instagram credentials. A failed request does not mean the Highlight is corrupted; it may simply be unavailable to this public tool.']),
  ('Saving your own Highlight content',[
   'If you manage the account, the most reliable route is to use Instagram’s own archive or account download features where available. Keeping original files separately is also a useful way to preserve content you created.',
   'For someone else’s Highlight, obtain permission before saving or reusing it. Respect the owner’s audience settings and the privacy of people shown in the media.']),
  ('Safe and responsible Highlight downloads',[
   'Highlights can contain personal photos, event details, location clues, and other information. Do not assume that content is free to distribute simply because a profile is public.',
   'Use this service only for media you own or are authorized to save. Never enter your Instagram password into an unrelated downloader.'])],
}

HOME_CONTENT = [
 ('What can you download with InstasavePro?', [
  'Use the main Instagram Video Downloader for supported public video posts and Reels. If you need another media type, open the dedicated Reels, Photo, Story, Carousel, or Highlights guide to see its specific link requirements and limitations.',
  'The tools are designed for content you own or have permission to save. Private posts, expired Stories, deleted media, and content protected by Instagram access controls are not supported.'
 ]),
 ('How the Instagram video downloader works', [
  'The process starts with a direct Instagram post or Reel URL. After you submit it, the server asks the media extractor to inspect the publicly accessible page and locate a downloadable stream. If a supported file is returned, the server sends it to your browser.',
  'InstasavePro does not host a searchable catalogue of Instagram posts. It processes the URL you submit for that request, and successful extraction depends on Instagram’s current availability and restrictions.'
 ]),
 ('Supported links and practical tips', [
  'Use a complete HTTPS link copied from the original Instagram post. A profile address, hashtag page, explore page, or text description is not a direct media link. Remove extra punctuation or spaces if they were copied along with the URL.',
  'If a post contains several media items, the result may be a ZIP archive. If you submit a Story, remember that it can expire or require authentication before the request is processed.'
 ]),
 ('Video quality and downloads on mobile', [
  'The available video quality depends on the source stream that Instagram exposes. InstasavePro does not guarantee a specific resolution, original camera quality, or file size. Always preview the downloaded file to confirm that it plays as expected.',
  'On a phone, check the browser download indicator or Files app. On a computer, check the browser’s Downloads list and choose a folder where you can find the file later.'
 ]),
 ('Privacy, safety and creator rights', [
  'You do not need to enter an Instagram password on this website. Do not share passwords, session cookies, or other account credentials with third-party download services. InstasavePro does not provide access to private accounts.',
  'Publicly viewable content can still be protected by copyright and privacy laws. Save your own media or get permission from the rights holder before reposting, editing, distributing, or using content commercially.'
 ]),
 ('When a download does not work', [
  'First confirm that the post still exists and is publicly accessible. Copy the link again from Instagram, check that it is a direct post URL, and retry after a short wait if the platform is temporarily limiting requests.',
  'If the post requires authentication or remains unavailable, do not try to bypass its restrictions. Ask the owner to send you an authorized copy instead.'
 ]),
]


# Full-length editorial articles generated for the SEO content library.
ARTICLE_FILES={}
ARTICLE_MANIFEST=ROOT/'content'/'articles'/'index.json'
if ARTICLE_MANIFEST.exists():
 import json as _json
 for _item in _json.loads(ARTICLE_MANIFEST.read_text(encoding='utf-8'))[:MAX_ARTICLES]:
  _slug=_item['slug']
  ARTICLE_FILES[_slug]=ROOT/_item['file']
  ARTICLES[_slug]=(_item['title'],_item['description'],[])


DOWNLOAD_GUIDES={'instagram-highlights-without-login','instagram-carousel-posts-online-free'}
# --- SEO structured data (schema.org JSON-LD) ---
# Generated with json.dumps so the JSON is always valid. All URLs are built
# from DOMAIN, which comes from the SITE_URL environment variable.
# Only things visible on the page are described; no ratings/reviews.
import json as _json
def _ld(*objs):
 return ''.join('<script type="application/ld+json">'+_json.dumps(o,ensure_ascii=False)+'</script>' for o in objs)
def _site_schema():
 return _ld({'@context':'https://schema.org','@graph':[
  {'@type':'WebSite','@id':DOMAIN+'/#website','name':APP_NAME,'url':DOMAIN+'/',
   'publisher':{'@id':DOMAIN+'/#organization'}},
  {'@type':'Organization','@id':DOMAIN+'/#organization','name':APP_NAME,'url':DOMAIN+'/',
   'logo':DOMAIN+'/static/instasavepro-logo.svg'}]})
def _breadcrumb(items):
 return {'@context':'https://schema.org','@type':'BreadcrumbList','itemListElement':[
  {'@type':'ListItem','position':i+1,'name':name,'item':DOMAIN+path} for i,(name,path) in enumerate(items)]}
def _web_app(name,path,description):
 return {'@context':'https://schema.org','@type':'WebApplication','@id':DOMAIN+path+'#webapplication','name':name,'url':DOMAIN+path,'publisher':{'@id':DOMAIN+'/#organization'},
  'description':description,'applicationCategory':'MultimediaApplication','operatingSystem':'Any',
  'offers':{'@type':'Offer','price':'0','priceCurrency':'USD'}}
def _faq_page(faqs):
 return {'@context':'https://schema.org','@type':'FAQPage','mainEntity':[
  {'@type':'Question','name':q,'acceptedAnswer':{'@type':'Answer','text':ans}} for q,ans in faqs]}
# Home page FAQs: single source of truth — the template renders these exact
# questions/answers and the FAQPage schema is built from the same list.
HOME_FAQS=[
 ('Is InstasavePro free?','Yes, there is no signup or payment required to use the downloader.'),
 ('Can I download from private accounts?','No. The service does not bypass private or restricted media permissions.'),
 ('Do I need to enter my Instagram password?','No. We never request your Instagram login credentials.'),
 ('Why does a download sometimes fail?','Instagram may restrict automated access, a post may be unavailable, or content may require authentication. Availability is not guaranteed.'),
 ('Is InstasavePro connected to Instagram?','No. InstasavePro is an independent tool and is not affiliated with Meta or Instagram.'),
 ('Which video links can I submit?','Submit a direct HTTPS Instagram post or Reel link. Profile pages, hashtag pages, and search pages are not direct media links.'),
 ('Where does my downloaded video go?','On desktop, check your browser Downloads folder. On mobile, check the browser download list or your device Files app.'),
 ('Can I download videos for commercial reuse?','Only when you have the necessary rights or permission. Public availability does not remove copyright restrictions.'),
 ('What happens if Instagram changes its systems?','Platform changes can temporarily affect extraction. We may update the tool, but cannot guarantee uninterrupted access to every public post.'),
]

def context(request,**extra):
 return {'request':request,'site_url':DOMAIN,'support_email':CONTACT,'ads_id':ADS_ID,'pages':PAGES,'articles':ARTICLES,'media_cards':MEDIA_CARDS,'article_images':ARTICLE_IMAGES,'page_faqs':PAGE_FAQS,'page_steps':PAGE_STEPS,'page_content':PAGE_CONTENT,'home_content':HOME_CONTENT,'article_extra':ARTICLE_EXTRA,'soon_kinds':COMING_SOON,'download_guides':{k:v for k,v in ARTICLES.items() if k in DOWNLOAD_GUIDES},'site_schema':_site_schema(),'page_schema':'','home_faqs':HOME_FAQS,**extra}

@app.get('/',response_class=HTMLResponse)
def home(request:Request):
 desc='Download publicly accessible Instagram videos online with InstasavePro, in HD when available. Free, fast, and no Instagram login required.'
 schema=_ld(_web_app('InstasavePro Instagram Video Downloader','/',desc),_faq_page(HOME_FAQS))
 return templates.TemplateResponse(request=request,name='home.html',context=context(request,title='Download Instagram Videos in HD',description=desc,page_schema=schema))
@app.get('/instagram-video-downloader')
def old_video_landing():
 return RedirectResponse(url='/',status_code=301)

@app.get('/instagram-{kind}-downloader',response_class=HTMLResponse)
def landing(kind:str,request:Request):
 if kind not in PAGES:raise HTTPException(404)
 title,desc,heading,explanation=PAGES[kind]
 soon=kind in COMING_SOON
 if soon:
  label=kind.title()
  desc=f'The InstasavePro Instagram {label} downloader is coming soon. We are upgrading this tool to work reliably. Meanwhile, use our working Video, Reels, Photo and Carousel downloaders.'
  explanation=SOON_EXPLANATION.get(kind,explanation)
 schema=_ld(_web_app(title,f'/instagram-{kind}-downloader',desc),_faq_page(PAGE_FAQS[kind]),_breadcrumb([('Home','/'),(title,f'/instagram-{kind}-downloader')]))
 return templates.TemplateResponse(request=request,name='landing.html',context=context(request,coming_soon=soon,title=title,description=desc,heading=heading,explanation=explanation,kind=kind,og_image=MEDIA_CARDS[kind][0]['image'],soon_content=SOON_CONTENT.get(kind) if soon else None,page_schema=schema))
@app.get('/blog',response_class=HTMLResponse)
def blog(request:Request):
 schema=_ld({'@context':'https://schema.org','@type':'ItemList','name':'InstasavePro Instagram Guides','itemListElement':[{'@type':'ListItem','position':i+1,'url':DOMAIN+'/blog/'+slug,'name':art[0]} for i,(slug,art) in enumerate(ARTICLES.items())]},_breadcrumb([('Home','/'),('Blog','/blog')]))
 return templates.TemplateResponse(request=request,name='blog.html',context=context(request,title='Instagram Downloading Guides',description='Instagram downloading guides and tutorials: how to save Reels, Stories, Highlights and carousel posts, plus troubleshooting, quality and copyright tips.',og_image=ARTICLE_IMAGES[0],page_schema=schema))
@app.get('/blog/{slug}',response_class=HTMLResponse)
def article(slug:str,request:Request):
 if slug not in ARTICLES:raise HTTPException(404)
 if slug in ARTICLE_FILES and ARTICLE_FILES[slug].is_file():
  return HTMLResponse(templates.env.from_string(ARTICLE_FILES[slug].read_text(encoding='utf-8')).render(**context(request,slug=slug)))
 name,summary,sections=ARTICLES[slug]
 schema=_ld({'@context':'https://schema.org','@type':'Article','headline':name,'description':summary,'author':{'@type':'Person','name':'Jahanzaib'},'publisher':{'@type':'Organization','name':APP_NAME,'logo':{'@type':'ImageObject','url':DOMAIN+'/static/instasavepro-logo.svg'}},'mainEntityOfPage':DOMAIN+'/blog/'+slug},_breadcrumb([('Home','/'),('Blog','/blog'),(name,'/blog/'+slug)]))
 return templates.TemplateResponse(request=request,name='article.html',context=context(request,title=name,description=summary,article_title=name,summary=summary,sections=sections,slug=slug,page_schema=schema))
LEGAL={
 'about':('About InstasavePro','InstasavePro is an independent utility designed to help users save their own or otherwise authorized publicly accessible Instagram media. The service does not represent, endorse or belong to Instagram or Meta. Results depend on platform availability and access restrictions.'),
 'contact':('Contact Us',f'For technical support, copyright claims, privacy enquiries, or feedback, contact {CONTACT_TEXT}. Include the relevant public URL and a description of your issue. Do not send account passwords or sensitive personal information.'),
 'privacy-policy':('Privacy Policy','This Privacy Policy explains what information InstasavePro processes when you use our Instagram downloader tools, why we process it, and the choices you have.'),
 'terms-of-service':('Terms of Service','Use this website only for lawful purposes and media you own or are authorized to download. Do not use the service to infringe copyright, invade privacy, access restricted accounts, or circumvent security mechanisms. Availability and quality are not guaranteed. We may restrict access to protect the service. This independent site is not affiliated with Instagram or Meta.'),
 'disclaimer':('Disclaimer','InstasavePro is an independent website, not affiliated with, sponsored by, or endorsed by Instagram or Meta. Instagram is a trademark of its respective owner. The service may fail for private, removed, expired or rate-limited content. Users are responsible for copyright, privacy, and platform-compliant use.'),
 'dmca':('Copyright & Takedown Requests',f'If you believe content processed through this service violates your rights, contact {CONTACT_TEXT} with the relevant URL, identification of the copyrighted work, your contact information, and a good-faith statement describing the alleged infringement. We review actionable requests. We do not host a persistent catalogue of Instagram media.'),
}

# Expanded Privacy Policy sections (rendered as headed sections on the page).
# OWNER / LEGAL REVIEW: confirm the cookie, advertising and retention wording
# matches the providers actually enabled on the live site before publishing.
PRIVACY_SECTIONS=[
 ('Information we process',[
  'When you submit a public Instagram link, our server processes that URL to retrieve the media you requested. We do not ask for your Instagram username, password, or session cookies, and the tools work without an Instagram login.',
  'Downloaded media is handled temporarily to complete your download. We do not deliberately store downloaded media permanently and we do not maintain a catalogue of Instagram content.']),
 ('Server logs',[
  'Our hosting provider automatically records basic server logs, which may include your IP address, browser type, the pages and tools you requested, and the date and time of each request. Logs are used for security, abuse prevention, and troubleshooting, and are kept only as long as needed for those purposes.']),
 ('Cookies',[
  'InstasavePro itself uses only the minimum technical storage needed for the site to function. We do not use cookies to build advertising profiles of our visitors.',
  'Third-party services embedded in or linked from this site, such as advertising providers, may set their own cookies. Those cookies are governed by the third party’s own privacy policy. You can block or delete cookies in your browser settings; the download tools will still work.']),
 ('Third-party advertising (Google AdSense)',[
  'We may show advertising provided by third-party advertising partners, including Google AdSense. These partners may use cookies and similar technologies to serve ads based on your visits to this and other websites.',
  'You can opt out of personalised advertising by visiting Google Ads Settings (adssettings.google.com) or the industry opt-out page at aboutads.info. For more information about how Google uses data, see Google’s Privacy & Terms (policies.google.com/technologies/partner-sites).']),
 ('Children',[
  'InstasavePro is not directed at children under 13, and we do not knowingly collect personal information from children. If you believe a child has provided personal information through this site, contact us and we will delete it.']),
 ('Data retention',[
  'Temporary files created while processing a download are removed after the response is delivered. Server logs are retained for a limited period for security and troubleshooting and are then deleted or anonymised. Emails you send us are kept only as long as needed to handle your enquiry.']),
 ('Your choices and contact',[
  'You may contact us to ask what information we hold about you, to request correction or deletion, or to report a privacy concern. We will respond within a reasonable time.']),
]
LEGAL_META={
 'about':'About InstasavePro, an independent tool for saving your own or authorised public Instagram videos, Reels, photos, Stories, carousels and Highlights. Not affiliated with Instagram or Meta.',
 'contact':'Contact InstasavePro for technical support, copyright claims, privacy enquiries or feedback about our Instagram downloader tools.',
 'privacy-policy':'How InstasavePro handles your data: submitted URLs, server logs, cookies, third-party advertising such as Google AdSense and how to opt out, children, and data retention.',
 'terms-of-service':'The terms for using InstasavePro: lawful use only, download media you own or are authorised to save, no copyright infringement or bypassing of account restrictions.',
 'disclaimer':'InstasavePro is an independent website, not affiliated with Instagram or Meta. Read our disclaimer on availability, copyright, privacy and responsible use of the tools.',
 'dmca':'How to send a copyright or takedown request to InstasavePro, including the information we need to review and act on your claim.',
}

ALLOWED={'www.instagram.com','instagram.com','m.instagram.com','instagr.am'}
def validate_url(raw):
 if not isinstance(raw,str) or len(raw)>1000:raise HTTPException(400,'Paste a valid Instagram URL.')
 try:p=urlparse(raw.strip())
 except ValueError:raise HTTPException(400,'Invalid URL.')
 if p.scheme!='https' or p.hostname not in ALLOWED or p.username or p.password or p.port:raise HTTPException(400,'Only secure Instagram links are supported.')
 if not re.match(r'^/(p|reel|reels|tv|stories)/[\w.-]+',p.path):raise HTTPException(400,'Paste a direct public post, Reel or Story URL.')
 return raw.strip()

def _igram_error(response):
 try:
  body=response.json()
 except ValueError:
  body={}
 error=body.get('error',{}) if isinstance(body,dict) else {}
 code=error.get('code','') if isinstance(error,dict) else ''
 message=error.get('message','') if isinstance(error,dict) else ''
 if response.status_code == 401:
  return 'IGramAPI key missing or invalid. Add your key to the IGRAM_API_KEY setting in the .env file.'
 if response.status_code == 402 or code == 'quota_exceeded':
  return 'IGramAPI free monthly credits have been used. Check your IGramAPI dashboard.'
 if response.status_code == 403 or code == 'plan_upgrade_required':
  return 'This IGramAPI feature requires a paid plan. Stories and Highlights are not included in the free plan.'
 if response.status_code == 429:
  return 'IGramAPI rate limit reached. Please wait a minute and try again.'
 return message or 'IGramAPI could not retrieve this public Instagram media. Check the link and try again.'


def _igram_headers():
 return {'Authorization':f'Bearer {IGRAM_API_KEY}','Accept':'application/json'}


def _safe_filename(value, fallback):
 value=re.sub(r'[^A-Za-z0-9._-]+','_',str(value or fallback)).strip('._')
 return (value or fallback)[:100]


def _download_from_igram(media_url, media_type, work, index, audio_url=None):
 payload={'type':media_type,'url':media_url,'filename':f'instasave_{index:02d}'}
 if audio_url:
  payload['audio_url']=audio_url
 try:
  response=requests.post(IGRAM_API_BASE+'/v1/downloads',headers={**_igram_headers(),'Content-Type':'application/json'},json=payload,timeout=(10,45))
 except requests.RequestException:
  raise HTTPException(502,'Could not connect to IGramAPI. Please try again shortly.')
 if not response.ok:
  raise HTTPException(422,_igram_error(response))
 data=response.json()
 download_url=data.get('download_url')
 if not isinstance(download_url,str):
  raise HTTPException(502,'IGramAPI did not return a download link.')
 parsed=urlparse(download_url)
 if parsed.scheme!='https' or not parsed.hostname:
  raise HTTPException(502,'IGramAPI returned an invalid download link.')
 # The signed URL is supplied by IGramAPI; reject local/private IP targets as a basic SSRF safeguard.
 try:
  address=ipaddress.ip_address(parsed.hostname.strip('[]'))
  if not address.is_global:
   raise HTTPException(502,'IGramAPI returned an unsafe download host.')
 except ValueError:
  if parsed.hostname.lower() in {'localhost','localhost.localdomain'}:
   raise HTTPException(502,'IGramAPI returned an unsafe download host.')
 try:
  with requests.get(download_url,stream=True,timeout=(10,60)) as file_response:
   file_response.raise_for_status()
   content_length=int(file_response.headers.get('Content-Length') or 0)
   if content_length>250*1024*1024:
    raise HTTPException(413,'This media file is larger than the 250 MB test limit.')
   content_type=file_response.headers.get('Content-Type','').split(';')[0].lower()
   ext='.jpg' if media_type=='image' else '.mp4'
   if 'png' in content_type: ext='.png'
   if 'webp' in content_type: ext='.webp'
   if 'jpeg' in content_type or 'jpg' in content_type: ext='.jpg'
   if 'video' in content_type or media_type=='video': ext='.mp4'
   filename=work/f'{index:02d}_{_safe_filename(data.get("filename"),"media")}'
   if filename.suffix.lower() not in {'.mp4','.jpg','.jpeg','.png','.webp'}:
    filename=filename.with_suffix(ext)
   total=0
   with filename.open('wb') as output:
    for chunk in file_response.iter_content(chunk_size=1024*256):
     if not chunk: continue
     total+=len(chunk)
     if total>250*1024*1024:
      raise HTTPException(413,'This media file is larger than the 250 MB test limit.')
     output.write(chunk)
   if total==0:
    raise HTTPException(422,'IGramAPI returned an empty media file.')
   return filename
 except requests.RequestException:
  raise HTTPException(502,'IGramAPI created a download link, but the media file could not be retrieved.')


def _collect_items(data):
 """Story / Highlight / unknown shapes: collect media from any list of items in the response."""
 found=[]
 def pick(e):
  fm=(e.get('formats') or [{}])
  url=e.get('video_url') or e.get('image_url') or e.get('url') or e.get('download_url') or (fm[0].get('url') if isinstance(fm[0],dict) else None)
  if not isinstance(url,str) or not url.startswith('https://'):return None
  t=str(e.get('type') or e.get('media_type') or '').lower()
  video='video' in t or 'reel' in t or '.mp4' in url.split('?')[0].lower() or bool(e.get('video_url'))
  return ('video' if video else 'image',url,e.get('audio_url'))
 for key in ('slides','items','stories','media','highlight_items'):
  lst=data.get(key)
  if isinstance(lst,list):
   for e in lst:
    if isinstance(e,dict):
     it=pick(e)
     if it:found.append(it)
   if found:break
 if not found:
  it=pick(data)
  if it:found.append(it)
 log.info('IGramAPI generic extraction: keys=%s items=%d',sorted(data.keys()) if isinstance(data,dict) else type(data),len(found))
 if not found:
  raise HTTPException(422,'IGramAPI did not return downloadable media for this link. The Story may have expired, or the account may be private.')
 return found[:40]


def _download_with_igram(url, work):
 try:
  response=requests.get(IGRAM_API_BASE+'/v1/media',headers=_igram_headers(),params={'url':url},timeout=(10,45))
 except requests.RequestException:
  raise HTTPException(502,'Could not connect to IGramAPI. Please try again shortly.')
 if not response.ok:
  raise HTTPException(422,_igram_error(response))
 data=response.json()
 media_type=str(data.get('media_type','')).lower()
 items=[]
 if media_type=='carousel':
  slides=data.get('slides') or []
  if not slides:
   raise HTTPException(422,'IGramAPI did not return any downloadable carousel slides.')
  if len(slides)>20:
   slides=slides[:20]
  for slide in slides:
   kind=str(slide.get('type','')).lower()
   media_url=slide.get('url')
   if kind in {'image','photo'} and media_url:
    items.append(('image',media_url,None))
   elif kind in {'video','reel'} and media_url:
    items.append(('video',media_url,slide.get('audio_url')))
 elif media_type in {'image','photo'}:
  slides=data.get('slides') or []
  media_url=(slides[0].get('url') if slides else None) or data.get('image_url') or data.get('thumbnail')
  if media_url: items.append(('image',media_url,None))
 elif media_type in {'video','reel'}:
  formats=data.get('formats') or []
  best=formats[0] if formats else {}
  media_url=best.get('url') or data.get('video_url')
  if media_url: items.append(('video',media_url,best.get('audio_url')))
 else:
  items=_collect_items(data)

 if not items:
  raise HTTPException(422,'IGramAPI found the post but did not return downloadable media.')
 files=[]
 for index,(kind,media_url,audio_url) in enumerate(items,1):
  files.append(_download_from_igram(media_url,kind,work,index,audio_url))
 if len(files)==1:
  return files[0]
 zip_path=work/'instasave_carousel.zip'
 with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as archive:
  for file_path in files:
   archive.write(file_path,arcname=file_path.name)
 return zip_path


def _download_with_ytdlp(url, work):
 opts={'outtmpl':str(work/'%(autonumber)02d_%(id)s.%(ext)s'),'format':'best[ext=mp4]/best','noplaylist':False,'quiet':True,'no_warnings':True,'restrictfilenames':True,'socket_timeout':15,'retries':1,'fragment_retries':1,'extractor_retries':1,'max_filesize':250*1024*1024,'playlistend':20,'ignoreerrors':False}
 with yt_dlp.YoutubeDL(opts) as ydl: ydl.download([url])
 files=[p for p in work.iterdir() if p.is_file() and p.stat().st_size]
 if not files: raise ValueError('No downloadable public media was found.')
 if len(files)>1:
  zip_path=work/'instasave_download.zip'
  with zipfile.ZipFile(zip_path,'w',zipfile.ZIP_DEFLATED) as archive:
   for file_path in files: archive.write(file_path,arcname=file_path.name)
  return zip_path
 return files[0]


@app.post('/api/download')
def download(payload:dict):
 url=validate_url(payload.get('url',''))
 work=Path(tempfile.mkdtemp(prefix='instasave_'))
 try:
  # IGramAPI supports public posts, Reels and carousels on its standard/free endpoints.
  # Story/Highlight URLs remain on the existing extractor because IGramAPI lists those APIs as paid.
  is_story='/stories/' in urlparse(url).path
  if is_story and COMING_SOON & {'story','highlights'}:
   raise HTTPException(503,'Story and Highlight downloads are coming soon. Please try Video, Reels, Photo or Carousel.')
  method='igramapi' if IGRAM_API_KEY else 'yt-dlp'
  log.info('DOWNLOAD start method=%s story=%s url=%s',method,is_story,url)
  if method=='igramapi':
   try:
    result=_download_with_igram(url,work)
   except HTTPException as ig_err:
    if not is_story:raise
    log.warning('IGramAPI story/highlight failed status=%s detail=%s; trying yt-dlp',ig_err.status_code,ig_err.detail)
    alt=work/'yt';alt.mkdir(exist_ok=True)
    try:result=_download_with_ytdlp(url,alt)
    except Exception:
     log.exception('yt-dlp fallback also failed');raise ig_err
  else:
   result=_download_with_ytdlp(url,work)
  return FileResponse(result,filename=result.name,media_type='application/zip' if result.suffix=='.zip' else 'application/octet-stream',background=BackgroundTask(shutil.rmtree,work,ignore_errors=True))
 except HTTPException as e:
  log.warning('DOWNLOAD failed status=%s detail=%s url=%s',e.status_code,e.detail,url)
  shutil.rmtree(work,ignore_errors=True)
  raise
 except Exception:
  log.exception('DOWNLOAD crashed method=%s url=%s',locals().get('method'),url)
  shutil.rmtree(work,ignore_errors=True)
  raise HTTPException(422,'Could not access downloadable public media for this link. Check that the post is public and still available, then try again.')

@app.get('/robots.txt')
def robots():return PlainTextResponse(f'User-agent: *\nAllow: /\nDisallow: /api/\nSitemap: {DOMAIN}/sitemap.xml\n')
@app.get('/sitemap.xml')
def sitemap():
 from xml.sax.saxutils import escape
 paths=['/','/blog']+[f'/instagram-{k}-downloader' for k in PAGES]+[f'/blog/{s}' for s in ARTICLES]+[f'/{s}' for s in LEGAL]
 return PlainTextResponse('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">'+''.join(f'<url><loc>{escape(DOMAIN+p)}</loc><lastmod>2026-12-17</lastmod></url>' for p in paths)+'</urlset>',media_type='application/xml')
@app.get('/ads.txt')
def ads():
 return PlainTextResponse(f'google.com, {ADS_ID}, DIRECT, f08c47fec0942fa0\n' if re.fullmatch(r'pub-\d+',ADS_ID) else '# Configure ADSENSE_PUBLISHER_ID after approval.\n')
@app.get('/health')
def health():return {'status':'ok','name':APP_NAME}

@app.get('/{slug}',response_class=HTMLResponse)
def legal(slug:str,request:Request):
 if slug not in LEGAL:raise HTTPException(404)
 title,body=LEGAL[slug]
 return templates.TemplateResponse(request=request,name='legal.html',context=context(request,title=title,description=LEGAL_META.get(slug,title+' – '+APP_NAME),heading=title,body=body,sections=PRIVACY_SECTIONS if slug=='privacy-policy' else None,page_schema=_ld(_breadcrumb([('Home','/'),(title,'/'+slug)]))))
