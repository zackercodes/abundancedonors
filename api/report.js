// Receives a data-correction report from the Analysis page and forwards it by email.
// The destination lives only in the REPORT_TO environment variable, never in the page.
const clean = (v, n) => String(v == null ? '' : v).replace(/\r/g, '').trim().slice(0, n);

module.exports = async (req, res) => {
  if (req.method !== 'POST') { res.setHeader('Allow', 'POST'); return res.status(405).json({ok: false, error: 'method'}); }
  const origin = req.headers.origin || '';
  if (origin && !/^https:\/\/((www\.)?abundancedonors\.org|abundancedonors[a-z0-9-]*\.vercel\.app)$/.test(origin)) return res.status(403).json({ok: false, error: 'origin'});
  const b = req.body && typeof req.body === 'object' ? req.body : {};
  if (clean(b.website, 200)) return res.status(200).json({ok: true}); // honeypot: bots fill it, people never see it
  const message = clean(b.message, 5000);
  if (message.length < 10) return res.status(400).json({ok: false, error: 'message'});
  const to = process.env.REPORT_TO;
  if (!to) return res.status(500).json({ok: false, error: 'not configured'});
  const payload = {
    _subject: 'abundancedonors.org: data correction', _template: 'table', _captcha: 'false',
    'What looks wrong': message,
    'Source link': clean(b.source, 500) || '(none given)',
    'From': clean(b.contact, 200) || '(anonymous)',
    'Sent': new Date().toISOString(),
  };
  try {
    const r = await fetch('https://formsubmit.co/ajax/' + encodeURIComponent(to), {
      method: 'POST',
      headers: {'Content-Type': 'application/json', Accept: 'application/json', Origin: 'https://abundancedonors.org', Referer: 'https://abundancedonors.org/'},
      body: JSON.stringify(payload), signal: AbortSignal.timeout(8000),
    });
    const text = await r.text(); let j = {}; try { j = JSON.parse(text); } catch (e) {}
    if (!r.ok || String(j.success) === 'false') { console.error('report: mail relay refused', r.status, text.slice(0, 300)); return res.status(502).json({ok: false, error: 'relay'}); }
    console.log('report: delivered', message.length, 'chars');
    return res.status(200).json({ok: true});
  } catch (e) { console.error('report: mail relay failed', String(e)); return res.status(502).json({ok: false, error: 'relay'}); }
};
