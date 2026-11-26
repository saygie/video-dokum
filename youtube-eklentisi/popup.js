function readTranscript() {
  const panel = document.querySelector('ytd-engagement-panel-section-list-renderer[target-id*="transcript"]:not([visibility="ENGAGEMENT_PANEL_VISIBILITY_HIDDEN"])');
  if (!panel) return [];
  const oldRows = Array.from(panel.querySelectorAll('ytd-transcript-segment-renderer'));
  if (oldRows.length) return oldRows.map(row => row.querySelector('.segment-text')?.textContent.trim()).filter(Boolean);
  const segments = panel.querySelectorAll('transcript-segment-view-model, yt-transcript-segment-view-model');
  return Array.from(segments, row => {
    const text = row.querySelector('[class*="segment-text"], [class*="SegmentText"]');
    if (text) return text.textContent.trim();
    return row.innerText.trim().replace(/^(?:\d+:)?\d+:\d{2}\s*/, '').trim();
  }).filter(Boolean);
}
document.querySelector('#save').onclick = async () => {
  const msg = document.querySelector('#msg');
  try {
    const [tab] = await chrome.tabs.query({active:true,currentWindow:true});
    if (!tab.url || !['www.youtube.com','m.youtube.com','youtube.com'].includes(new URL(tab.url).hostname)) throw Error('YouTube video sekmesini aÃ§.');
    const [entry] = await chrome.scripting.executeScript({target:{tabId:tab.id},func:readTranscript});
    if (!entry.result?.length) throw Error('KonuÅŸma satÄ±rlarÄ± bulunamadÄ±. Paneli aÃ§Ä±p yÃ¼klenmesini bekle. Gerekirse paneldeki metni sitenin HazÄ±r metin bÃ¶lÃ¼mÃ¼ne yapÄ±ÅŸtÄ±r.');
    const url = URL.createObjectURL(new Blob([entry.result.join('\n')],{type:'text/plain;charset=utf-8'}));
    const a = document.createElement('a');a.href=url;a.download=(new URL(tab.url).searchParams.get('v')||'video')+'-konusma.txt';a.click();
    msg.textContent=entry.result.length+' konuÅŸma satÄ±rÄ± indirilmeye hazÄ±rlandÄ±.';
    setTimeout(()=>URL.revokeObjectURL(url),2000);
  } catch (err) {msg.textContent=err.message;}
};
