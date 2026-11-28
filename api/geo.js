// Tells the page which US state the visitor appears to be in, so the thank-you banner can start on their state.
// Reads the region Vercel attaches to the request; nothing is stored or logged.
module.exports = (req, res) => {
  const country = String(req.headers['x-vercel-ip-country'] || ''), region = String(req.headers['x-vercel-ip-country-region'] || '');
  res.setHeader('Cache-Control', 'private, no-store');
  res.status(200).json({state: country === 'US' && /^[A-Z]{2}$/.test(region) ? region : null});
};
