async function 刷新报告() {
  const rows = await 租约台.getJSON('/api/互证');
  const tb = document.getElementById('报告表');
  tb.innerHTML = '';
  for (const r of rows) {
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + 租约台.安全文本(r.报告号) + '</td>' +
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.时刻)) + '</td>' +
      '<td>' + 租约台.安全文本(r.结论) + '</td>' +
      '<td>' + (r.是否对齐 ? '对齐' : '有差异') + '</td>' +
      '<td>' + 租约台.安全文本(r.占坑成功数) + '</td>' +
      '<td>' + 租约台.安全文本(r.争用失败数) + '</td>' +
      '<td>' + 租约台.安全文本(r.影子归档数) + '</td>' +
      '<td>' + 租约台.安全文本(r.差异摘要) + '</td>';
    tb.appendChild(tr);
  }
}

async function 刷新留痕() {
  const rows = await 租约台.getJSON('/api/留痕');
  const tb = document.getElementById('留痕表');
  tb.innerHTML = '';
  for (const r of rows.slice(0, 30)) {
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + 租约台.安全文本(租约台.格式化时刻(r.时刻)) + '</td>' +
      '<td>' + 租约台.安全文本(r.操作) + '</td>' +
      '<td>' + 租约台.安全文本(r.租约号) + '</td>' +
      '<td>' + 租约台.安全文本(r.详情) + '</td>';
    tb.appendChild(tr);
  }
}

document.getElementById('跑互证').onclick = async () => {
  const rep = await 租约台.postJSON('/api/互证/跑', {});
  document.getElementById('互证详情').textContent = JSON.stringify(rep, null, 2);
  await 刷新报告();
  await 刷新留痕();
  await 刷新占坑轨互证();
};


async function 刷新占坑轨互证() {
  const 切流 = await 租约台.getJSON('/api/占坑/切流');
  const 影 = await 租约台.getJSON('/api/占坑/归档');
  const 池 = await 租约台.getJSON('/api/资源池');
  const tb = document.getElementById('占坑对账表');
  tb.innerHTML = '';
  for (const r of 池) {
    const 成 = 切流.filter((x) => x.池键 === r.池键 && x.结果 === '占坑成功').length;
    const 争 = 切流.filter((x) => x.池键 === r.池键 && x.结果 === '争用失败').length;
    const 影子 = 影.filter((x) => x.池键 === r.池键 && x.影子状态 === '影子').length;
    const 对齐 = 争 === 影子;
    const tr = document.createElement('tr');
    tr.innerHTML =
      '<td>' + 租约台.安全文本(r.池键) + '</td>' +
      '<td>' + 租约台.安全文本(r.已占 + '/' + r.容量) + '</td>' +
      '<td>' + 租约台.安全文本(成) + '</td>' +
      '<td>' + 租约台.安全文本(争) + '</td>' +
      '<td>' + 租约台.安全文本(影子) + '</td>' +
      '<td>' + (对齐 ? '<span class="徽章 已续约">争用与影子对账</span>' : '<span class="徽章 已回收">对不上</span>') + '</td>';
    tb.appendChild(tr);
  }
}

刷新报告();
刷新留痕();
刷新占坑轨互证();