// Häkchen „Weitergeleitet“ in der Übersicht (Reiter „Links“).
// Gespeichert pro Einladungscode im Script, die Tabelle wird nicht verändert.
function haken_(p) {
  if (!isAdmin_(p.admin)) return json_({ ok: false });
  const store = PropertiesService.getScriptProperties();
  if (p.code) {
    const code = String(p.code).toLowerCase();
    if (!/^[a-z0-9]{6,20}$/.test(code)) return json_({ ok: false });
    if (p.an === '1') store.setProperty('haken_' + code, new Date().toISOString());
    else store.deleteProperty('haken_' + code);
  }
  const all = store.getProperties(), haken = {};
  Object.keys(all).forEach(k => { if (k.indexOf('haken_') === 0) haken[k.slice(6)] = all[k]; });
  return json_({ ok: true, haken: haken });
}
