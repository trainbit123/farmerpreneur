let adminToken = null;

const statusEl = document.getElementById('status-live');
const loginForm = document.getElementById('login-form');

function setStatus(msg) {
  statusEl.textContent = msg;
}

function escapeHtml(value) {
  const div = document.createElement('div');
  div.textContent = String(value ?? '');
  return div.innerHTML;
}

async function apiGet(path) {
  const res = await fetch(path, {
    headers: { Authorization: `Bearer ${adminToken}` },
  });
  if (!res.ok) {
    throw new Error(`Request failed (${res.status})`);
  }
  return res.json();
}

async function refreshDashboard() {
  const [overview, buyers, disputes, logs] = await Promise.all([
    apiGet('/api/v1/admin/overview'),
    apiGet('/api/v1/admin/buyers'),
    apiGet('/api/v1/admin/disputes'),
    apiGet('/api/v1/admin/audit-logs'),
  ]);

  const c = overview.counts;
  document.getElementById('m-farmers').textContent = c.farmers;
  document.getElementById('m-buyers').textContent = c.buyers;
  document.getElementById('m-pending').textContent = c.pending_buyer_verifications;
  document.getElementById('m-fpos').textContent = c.registered_fpos;
  document.getElementById('m-standing').textContent = c.standing_crop_listings;
  document.getElementById('m-disputes').textContent = c.disputed_contracts;

  const buyersTbody = document.getElementById('buyers-tbody');
  buyersTbody.innerHTML = buyers
    .map(
      (b) => `
      <tr>
        <th scope="row">${escapeHtml(b.business_name || b.full_name)}</th>
        <td>${escapeHtml(b.buyer_type)}</td>
        <td>${escapeHtml(b.district)}, ${escapeHtml(b.state)}</td>
        <td>${escapeHtml(b.verification_status)}</td>
        <td>
          ${
            b.verification_status !== 'verified'
              ? `<button type="button" class="btn-verify" data-buyer-id="${escapeHtml(b.buyer_id)}">Verify Buyer</button>`
              : 'Verified'
          }
        </td>
      </tr>
    `
    )
    .join('');

  buyersTbody.querySelectorAll('.btn-verify').forEach((btn) => {
    btn.addEventListener('click', async () => {
      const buyerId = btn.getAttribute('data-buyer-id');
      const res = await fetch(`/api/v1/admin/buyers/${buyerId}/verify`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: `Bearer ${adminToken}`,
        },
        body: JSON.stringify({ status: 'verified', notes: 'Approved via Admin Console' }),
      });
      if (res.ok) {
        setStatus(`Buyer ${buyerId} verified and recorded in audit log.`);
        await refreshDashboard();
      }
    });
  });

  const disputesTbody = document.getElementById('disputes-tbody');
  disputesTbody.innerHTML =
    disputes.length === 0
      ? '<tr><td colspan="4">No active contract disputes.</td></tr>'
      : disputes
          .map(
            (d) => `
          <tr>
            <th scope="row">${escapeHtml(d.contract_id)}</th>
            <td>${escapeHtml(d.contract_status)}</td>
            <td>${escapeHtml(d.dispute_reason)}</td>
            <td>${escapeHtml(d.updated_at)}</td>
          </tr>
        `
          )
          .join('');

  const auditTbody = document.getElementById('audit-tbody');
  auditTbody.innerHTML = logs
    .map(
      (l) => `
      <tr>
        <th scope="row">${escapeHtml(l.action)}</th>
        <td>${escapeHtml(l.target_entity)}</td>
        <td>${escapeHtml(l.actor_user_id || 'system')}</td>
        <td>${escapeHtml(l.created_at)}</td>
      </tr>
    `
    )
    .join('');
}

loginForm.addEventListener('submit', async (event) => {
  event.preventDefault();
  const phone = document.getElementById('admin-phone').value.trim();
  const password = document.getElementById('admin-password').value;

  try {
    const res = await fetch('/api/v1/auth/login', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ phone, password }),
    });
    if (!res.ok) {
      setStatus('Login failed. Verify phone and password.');
      return;
    }
    const data = await res.json();
    if (!['platform_admin', 'gov_info_admin'].includes(data.role)) {
      setStatus(`Access denied: account role '${data.role}' is not an administrator.`);
      return;
    }
    adminToken = data.access_token;
    setStatus(`Signed in as ${data.full_name} (${data.role}). Dashboard synced.`);
    await refreshDashboard();
  } catch (err) {
    setStatus(`Network error: ${err.message}`);
  }
});
