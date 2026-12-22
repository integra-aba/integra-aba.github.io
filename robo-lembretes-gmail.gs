/**
 * Integra ABA – robô que envia os lembretes por e-mail para as ATs.
 * Roda no Gmail do suporte (integra.aba.app@gmail.com), a cada 15 minutos.
 *
 * Antes de usar, troque CHAVE pelo valor que apareceu no SQL ("chave_do_robo").
 */
const SUPABASE_URL = 'https://otpueddkyyxwgteuyxmx.supabase.co';
const SUPABASE_KEY = 'sb_publishable_5pFSMzUgkuq7ybI4w5M8FA__ftCVxB0';
const CHAVE = 'COLE_AQUI_A_CHAVE_DO_ROBO';

function enviarLembretes() {
  const res = UrlFetchApp.fetch(SUPABASE_URL + '/rest/v1/rpc/pop_due_reminders', {
    method: 'post',
    contentType: 'application/json',
    headers: { apikey: SUPABASE_KEY, Authorization: 'Bearer ' + SUPABASE_KEY },
    payload: JSON.stringify({ p_secret: CHAVE }),
    muteHttpExceptions: true
  });
  if (res.getResponseCode() !== 200) {
    console.error('Supabase respondeu ' + res.getResponseCode() + ': ' + res.getContentText());
    return;
  }
  const lista = JSON.parse(res.getContentText());
  lista.forEach(function (l) {
    try {
      const opts = { name: (l.from_name ? l.from_name + ' · ' : '') + 'Integra ABA' };
      if (l.reply_to) opts.replyTo = l.reply_to;
      MailApp.sendEmail(l.to_email, l.subject, l.body, opts);
    } catch (e) {
      console.error('Falhou para ' + l.to_email + ': ' + e);
    }
  });
  if (lista.length) console.log(lista.length + ' lembrete(s) enviado(s).');
}

function limpezaSemanal() {
  UrlFetchApp.fetch(SUPABASE_URL + '/rest/v1/rpc/purge_old_reminders', {
    method: 'post', contentType: 'application/json',
    headers: { apikey: SUPABASE_KEY, Authorization: 'Bearer ' + SUPABASE_KEY },
    payload: JSON.stringify({ p_secret: CHAVE }), muteHttpExceptions: true
  });
}

/** Rode esta função UMA vez: ela cria os horários automáticos. */
function instalar() {
  ScriptApp.getProjectTriggers().forEach(function (t) { ScriptApp.deleteTrigger(t); });
  ScriptApp.newTrigger('enviarLembretes').timeBased().everyMinutes(15).create();
  ScriptApp.newTrigger('limpezaSemanal').timeBased().onWeekDay(ScriptApp.WeekDay.SUNDAY).atHour(3).create();
  enviarLembretes();
}
