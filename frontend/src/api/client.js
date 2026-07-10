const BASE = '/api';

async function handle(res) {
  if (!res.ok) {
    const text = await res.text();
    throw new Error(text || `Request failed: ${res.status}`);
  }
  return res.json();
}

export function createInteraction(form) {
  return fetch(`${BASE}/interactions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      hcp_name: form.hcpName,
      interaction_type: form.interactionType,
      interaction_date: form.date && form.time ? `${form.date}T${form.time}:00` : new Date().toISOString(),
      topics_discussed: form.topicsDiscussed,
      outcomes: form.outcomes,
      follow_up_actions: form.followUpActions,
      sentiment: form.sentiment,
      materials_shared: form.materialsShared,
      samples_distributed: form.samplesDistributed,
      source_channel: 'form',
    }),
  }).then(handle);
}

export function sendChatMessage(sessionId, message) {
  return fetch(`${BASE}/chat`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ session_id: sessionId, message }),
  }).then(handle);
}
