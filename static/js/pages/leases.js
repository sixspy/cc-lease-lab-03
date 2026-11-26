async function 填池下拉(sel) {
  const rows = await 租约台.getJSON('/api/资源池');
  sel.innerHTML = '';
  for (const r of rows) {
    if (!r.启用) continue;
    const o = document.createElement('option');
    o.value = r.池键;
    o.textContent = r.名称 + ' (' + r.池键 + ')';
    sel.appendChild(o);
  }
}

async function 刷新租约() {
  const st = document.getElementById('状态筛').value;
  const url = st ? '/api/租约?状态=' + encodeURIComponent(st) : '/api/租约';
  const rows = await 租约台.getJSON(url);
  const tb = document.getElementById('租约表');
  tb.innerHTML = '';
  for (const r of rows) {
    const tr = document.createElement('tr');
    const act = r.状态 === '待生效'
      ? '<button class="按钮" data-id="' + 租约台.安全文本(r.租约号) + '">激活</button>'
      : '';
    tr.innerHTML =
      '<td>' + 租约台.安全文本(r.租约号) + '</td>' +
      '<td>' + 租约台.安全文本(r.租户) + '</td>' +
      '<td>' + 租约台.安全文本(r.池键) + '</td>' +
      '<td>' + 租约台.状态徽章(r.状态) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.到期时刻)) + '</td>' +
      '<td>' + act + '</td>';
    tb.appendChild(tr);
  }
  tb.querySelectorAll('button').forEach((b) => {
    b.onclick = async () => {
      await 租约台.postJSON('/api/租约/激活', { 租约号: b.dataset.id });
      await 刷新租约();
    };
  });
}

document.getElementById('申领钮').onclick = async () => {
  const msg = document.getElementById('申领消息');
  try {
    const row = await 租约台.postJSON('/api/租约/申领', {
      池键: document.getElementById('申领池').value,
      租户: document.getElementById('申领租户').value,
      租期分钟: Number(document.getElementById('申领分钟').value),
      立即生效: document.getElementById('申领立即').value === '1',
    });
    msg.className = '消息 成';
    msg.textContent = '占坑成功：已申领 ' + row.租约号 + '，状态 ' + row.状态 + '（池已占与租约同票 +1）';
    await 刷新租约();
    await 刷新占坑轨();
  } catch (e) {
    const 争用 = String(e.message || '');
    msg.className = 争用.indexOf('争用失败') === 0 ? '消息 拒' : '消息';
    msg.textContent = 争用.indexOf('争用失败') === 0
      ? '争用失败已拒：' + 争用 + '（只留争用痕，未落生效租约）'
      : 争用;
    await 刷新租约();
    await 刷新占坑轨();
  }
};

async function 刷新占坑轨() {
  const 判据 = await 租约台.getJSON('/api/占坑/判据');
  document.getElementById('占坑判据').textContent = 判据.判据;

  const 切流 = await 租约台.getJSON('/api/占坑/切流');
  const tb = document.getElementById('占坑切流表');
  tb.innerHTML = '';
  for (const r of 切流.slice(0, 20)) {
    const tr = document.createElement('tr');
    const 成败 = r.结果 === '占坑成功' ? '<span class="徽章 生效中">占坑成功</span>' : '<span class="徽章 已回收">争用失败</span>';
    tr.innerHTML =
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.时刻)) + '</td>' +
      '<td>' + 租约台.安全文本(r.池键) + '</td>' +
      '<td>' + 租约台.安全文本(r.租约号) + '</td>' +
      '<td>' + 租约台.安全文本(r.租户) + '</td>' +
      '<td>' + 成败 + '</td>' +
      '<td>' + 租约台.安全文本(r.占坑号 || r.归档号) + '</td>' +
      '<td>' + 租约台.安全文本(r.拒因) + '</td>';
    tb.appendChild(tr);
  }

  const 影 = await 租约台.getJSON('/api/占坑/归档');
  const tb2 = document.getElementById('归档表');
  tb2.innerHTML = '';
  for (const r of 影.slice(0, 20)) {
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + 租约台.安全文本(r.归档号) + '</td>' +
      '<td>' + 租约台.安全文本(r.池键) + '</td>' +
      '<td>' + 租约台.安全文本(r.租约号) + '</td>' +
      '<td>' + 租约台.安全文本(r.租户) + '</td>' +
      '<td>' + 租约台.安全文本(r.影子状态) + '</td>' +
      '<td>' + 租约台.安全文本(r.拒因) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.入档时)) + '</td>';
    tb2.appendChild(tr);
  }

  const 占坑 = await 租约台.getJSON('/api/占坑');
  const tb3 = document.getElementById('占坑表');
  tb3.innerHTML = '';
  for (const r of 占坑.slice(0, 20)) {
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td><button class="链接" data-id="' + 租约台.安全文本(r.占坑号) + '">' + 租约台.安全文本(r.占坑号) + '</button></td>' +
      '<td>' + 租约台.安全文本(r.指纹) + '</td>' +
      '<td>' + 租约台.安全文本(r.池键) + '</td>' +
      '<td>' + 租约台.安全文本(r.租约号) + '</td>' +
      '<td>' + 租约台.安全文本(r.租户) + '</td>' +
      '<td>' + 租约台.安全文本(r.判据) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.占坑时)) + '</td>';
    tb3.appendChild(tr);
  }
  tb3.querySelectorAll('button').forEach((b) => {
    b.onclick = async () => {
      document.getElementById('占坑详情').textContent = '加载中…';
      try {
        const 详 = await 租约台.getJSON('/api/占坑/一条/' + encodeURIComponent(b.dataset.id));
        document.getElementById('占坑详情').textContent = JSON.stringify(详, null, 2);
      } catch (e) {
        document.getElementById('占坑详情').textContent = '读取占坑详情失败：' + e.message;
      }
    };
  });

  const o = await 租约台.getJSON('/api/概览');
  const box = document.getElementById('占坑摘要');
  box.innerHTML = '';
  for (const k of ['占坑成功', '争用失败', '影子归档']) {
    const d = document.createElement('div');
    d.className = '卡';
    d.innerHTML = '<small>' + 租约台.安全文本(k) + '</small><b>' + 租约台.安全文本(o[k]) + '</b>';
    box.appendChild(d);
  }
}

document.getElementById('刷新钮').onclick = () => { 刷新租约(); 刷新占坑轨(); };
document.getElementById('状态筛').onchange = () => 刷新租约();

填池下拉(document.getElementById('申领池'));
刷新租约();
刷新占坑轨();