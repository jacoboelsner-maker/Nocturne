// Renders docs/rooms/*.svg (written by test_rooms.py) to PNG. Run from the repo root: node tests/rooms/render_plans.js
const { chromium } = require('playwright'); const fs=require('fs');
(async()=>{const b=await chromium.launch(); for(const n of ['vista_plan','passage_plan','study_plan','lemon_walk_plan','terrace_west_plan']){const p=await b.newPage({deviceScaleFactor:1}); const svg=fs.readFileSync('docs/rooms/'+n+'.svg','utf8'); await p.setContent('<body style="margin:0">'+svg+'</body>'); const el=await p.$('svg'); await el.screenshot({path:'docs/rooms/'+n+'.png'}); } await b.close();})();
