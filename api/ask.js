// Retired: paid OpenAI/Vercel endpoint is intentionally disabled.
// ReproLens now uses the separately deployed Cloudflare Workers AI free-tier Worker.
module.exports = async function handler(req, res) {
  res.setHeader("Cache-Control","no-store");
  res.setHeader("Content-Type","application/json; charset=utf-8");
  res.status(410).end(JSON.stringify({
    error:"This paid endpoint is disabled. Configure the free ReproLens Cloudflare Worker and set window.REPROLENS_API_URL."
  }));
};
