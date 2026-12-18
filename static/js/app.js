// STARCOMP RAJAWALI - Interactive Dashboard & Presentation Controller
// Developed under the architectural direction of Key (Lead Architect)

let appData = null;
let currentYear = 2026;
let isEditMode = false;
let isPresentationMode = false;
let currentActiveTab = 'tab-kpi';
let currentProjectCategory = 'All';
let selectedOmsetGrowthPeriod = '2';
let selectedNotaGrowthPeriod = '2';

// Tab 1 (Ringkasan & Nota) Chart Filter & View States
let singleRevenueMode = 'monthly';
let singleRevenueChartType = 'line';
let distMetric = 'all';
let distChartType = 'bar';

// Multi-Year Chart Filter & View States
let revenueChartType = 'line';
let revenueMode = 'monthly';
let revenueYearPreset = 'all';

let ticketMetric = 'selesai';
let ticketChartType = 'line';
let ticketYearPreset = 'all';

// Chart instances
let chartTicketRatioInstance = null;
let chartMonthlyTicketsInstance = null;
let chartMonthlyRevenueLineInstance = null;
let chartRevenueMultiYearInstance = null;
let chartTicketsMultiYearInstance = null;
let chartProjectCategoriesInstance = null;
let chartProjectDistributionInstance = null;
let projectSearchQuery = '';

// Initialize on DOM loaded
document.addEventListener('DOMContentLoaded', () => {
  if (window.lucide) {
    lucide.createIcons();
  }
  setupKeyboardNavigation();
  fetchData();
});

// Helper currency formatter
function formatRupiah(num) {
  if (num === null || num === undefined) return 'Rp 0';
  return 'Rp ' + Number(num).toLocaleString('id-ID');
}

function formatRupiahShort(amount) {
  if (amount === null || amount === undefined || isNaN(amount)) return 'Rp 0';
  const sign = amount >= 0 ? '+' : '-';
  const abs = Math.abs(amount);
  if (abs >= 1000000000) {
    return `${sign}Rp ${(abs / 1000000000).toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} M`;
  }
  if (abs >= 1000000) {
    return `${sign}Rp ${(abs / 1000000).toLocaleString('id-ID', { minimumFractionDigits: 1, maximumFractionDigits: 1 })} Jt`;
  }
  return `${sign}${formatRupiah(abs)}`;
}

function formatNumber(num) {
  if (num === null || num === undefined) return '0';
  return Number(num).toLocaleString('id-ID');
}

// Toast Notification
function showToast(message, type = 'success') {
  const container = document.getElementById('toastContainer');
  if (!container) return;

  const toast = document.createElement('div');
  const bg = type === 'success' ? 'bg-emerald-600 text-white' : (type === 'error' ? 'bg-rose-600 text-white' : 'bg-slate-800 text-white');
  const iconName = type === 'success' ? 'check-circle' : (type === 'error' ? 'alert-octagon' : 'info');

  toast.className = `flex items-center space-x-2 px-4 py-3 rounded-xl shadow-xl text-xs font-semibold ${bg} transition-all transform translate-y-2 opacity-0 pointer-events-auto`;
  toast.innerHTML = `
    <i data-lucide="${iconName}" class="w-4 h-4"></i>
    <span>${message}</span>
  `;

  container.appendChild(toast);
  if (window.lucide) lucide.createIcons();

  setTimeout(() => {
    toast.classList.remove('translate-y-2', 'opacity-0');
  }, 10);

  setTimeout(() => {
    toast.classList.add('opacity-0', 'translate-y-2');
    setTimeout(() => toast.remove(), 300);
  }, 3500);
}

// Fetch Data from Server
async function fetchData() {
  try {
    const res = await fetch('/api/data');
    const json = await res.json();
    if (json.status === 'success') {
      appData = json.data;
      renderAllViews();
    } else {
      showToast('Gagal memuat data: ' + json.message, 'error');
    }
  } catch (err) {
    console.error('Fetch error:', err);
    showToast('Terjadi kesalahan saat memuat data', 'error');
  }
}

// Render All Views
function renderAllViews() {
  if (!appData) return;

  // Update headers & timestamps
  if (appData.company && appData.company.last_updated) {
    const footerElem = document.getElementById('footerLastUpdated');
    if (footerElem) footerElem.innerText = appData.company.last_updated;
  }

  updateYearSelectorUI();
  renderKPIView();
  renderMultiYearView();
  renderProjectsView();
  try {
    updatePresentationContent();
  } catch (e) {
    console.warn('Presentation content sync skipped:', e);
  }

  if (isEditMode) {
    document.querySelectorAll('.btn-edit-only').forEach(el => el.classList.remove('hidden'));
  } else {
    document.querySelectorAll('.btn-edit-only').forEach(el => el.classList.add('hidden'));
  }

  if (window.lucide) {
    lucide.createIcons();
  }
}

// Year Management
function changeYear(year) {
  currentYear = parseInt(year);
  updateYearSelectorUI();
  renderKPIView();
  renderMultiYearView();
  if (window.lucide) lucide.createIcons();
}

function updateYearSelectorUI() {
  const selYear = document.getElementById('selectYear');
  if (selYear && selYear.value !== String(currentYear)) {
    selYear.value = String(currentYear);
  }

  const presSelYear = document.getElementById('presSelectYear');
  if (presSelYear && presSelYear.value !== String(currentYear)) {
    presSelYear.value = String(currentYear);
  }

  [2021, 2022, 2023, 2024, 2025, 2026].forEach(y => {
    const btn = document.getElementById(`btnYear${y}`);
    if (btn) {
      if (y === currentYear) {
        btn.className = 'px-2.5 py-1 text-xs font-bold rounded-lg transition-all bg-white text-blue-700 shadow-sm';
      } else {
        btn.className = 'px-2.5 py-1 text-xs font-bold rounded-lg transition-all text-slate-600 hover:text-slate-900';
      }
    }
  });

  const bannerYear = document.getElementById('labelCurrentYearBanner');
  if (bannerYear) bannerYear.innerText = `Tahun Buku ${currentYear}`;
  
  const tableYear = document.getElementById('labelTableYear');
  if (tableYear) tableYear.innerText = currentYear;
}

function updatePresentationContent() {
  const presSelYear = document.getElementById('presSelectYear');
  if (presSelYear && presSelYear.value !== String(currentYear)) {
    presSelYear.value = String(currentYear);
  }
}

// Navigation Tabs
function switchTab(tabId) {
  currentActiveTab = tabId;
  const tabs = ['tab-kpi', 'tab-omset', 'tab-project'];
  tabs.forEach(t => {
    const el = document.getElementById(t);
    const navBtn = document.getElementById(`nav-${t}`);
    const presBtn = document.getElementById(`pres-${t}`);

    if (t === tabId) {
      if (el) el.classList.remove('hidden');
      if (navBtn) {
        navBtn.classList.remove('text-slate-600', 'hover:bg-slate-100');
        navBtn.classList.add('bg-blue-50', 'text-blue-700');
      }
      if (presBtn) {
        presBtn.className = 'pres-tab-btn px-3 py-1.5 rounded-lg font-bold transition-all text-blue-400 bg-blue-500/20 border border-blue-400/30 flex items-center space-x-1.5 shadow-sm';
      }
    } else {
      if (el) el.classList.add('hidden');
      if (navBtn) {
        navBtn.classList.remove('bg-blue-50', 'text-blue-700');
        navBtn.classList.add('text-slate-600', 'hover:bg-slate-100');
      }
      if (presBtn) {
        presBtn.className = 'pres-tab-btn px-3 py-1.5 rounded-lg font-semibold transition-all text-slate-400 hover:text-white flex items-center space-x-1.5';
      }
    }
  });

  if (tabId === 'tab-omset') {
    renderMultiYearCharts();
  } else if (tabId === 'tab-kpi') {
    renderKPICharts();
  } else if (tabId === 'tab-project') {
    renderProjectCharts();
  }

  // Auto trigger chart resize to fit current container
  setTimeout(() => {
    resizeAllActiveCharts();
  }, 60);

  if (window.lucide) lucide.createIcons();
}

// ================= TAB 1: KPI & NOTA =================
function renderKPIView() {
  const summary = (appData.annual_summaries && appData.annual_summaries[String(currentYear)]) || {};
  const tMasuk = summary.total_nota_masuk || 0;
  const tKeluar = summary.total_nota_keluar || 0;
  const tCancel = summary.total_nota_cancel || 0;
  const tOmset = summary.total_omset || 0;
  const compRate = summary.completion_rate || 0;
  const cancRate = summary.cancel_rate || 0;
  const avgOmset = summary.avg_monthly_omset || 0;

  // Update Banner
  const statOmsetBanner = document.getElementById('statTotalOmsetBanner');
  if (statOmsetBanner) statOmsetBanner.innerText = formatRupiah(tOmset);

  // Update 4 Cards
  const elMasuk = document.getElementById('statNotaMasuk');
  if (elMasuk) elMasuk.innerText = formatNumber(tMasuk);

  const elKeluar = document.getElementById('statNotaKeluar');
  if (elKeluar) elKeluar.innerText = formatNumber(tKeluar);

  const elCancel = document.getElementById('statNotaCancel');
  if (elCancel) elCancel.innerText = formatNumber(tCancel);

  const elOmsetCard = document.getElementById('statTotalOmsetCard');
  if (elOmsetCard) elOmsetCard.innerText = formatRupiah(tOmset);

  const elCompRate = document.getElementById('statCompletionRate');
  if (elCompRate) elCompRate.innerText = `${compRate}%`;

  const elCancRate = document.getElementById('statCancelRate');
  if (elCancRate) elCancRate.innerText = `${cancRate}%`;

  const elAvgOmset = document.getElementById('statAvgOmset');
  if (elAvgOmset) elAvgOmset.innerText = formatRupiah(avgOmset);

  // Ratio details under doughnut
  const elRS = document.getElementById('ratioValSelesai');
  if (elRS) elRS.innerText = formatNumber(tKeluar);
  const elRC = document.getElementById('ratioValCancel');
  if (elRC) elRC.innerText = formatNumber(tCancel);
  const elRM = document.getElementById('ratioValMasuk');
  if (elRM) elRM.innerText = formatNumber(tMasuk);

  const elCenterRate = document.getElementById('chartCenterRate');
  if (elCenterRate) elCenterRate.innerText = `${compRate}%`;

  renderMonthlyDetailTable();
  renderKPICharts();
}

function renderMonthlyDetailTable() {
  const tbody = document.getElementById('tbodyMonthlyDetail');
  if (!tbody) return;

  const months = (appData.monthly_data && appData.monthly_data[String(currentYear)]) || [];
  tbody.innerHTML = '';

  months.forEach((m, idx) => {
    const rate = m.nota_masuk > 0 ? ((m.nota_keluar / m.nota_masuk) * 100).toFixed(1) : 0;
    const tr = document.createElement('tr');
    tr.className = 'hover:bg-slate-50 transition-colors';
    tr.innerHTML = `
      <td class="py-3 px-4 font-bold text-slate-800">${m.month}</td>
      <td class="py-3 px-4 text-right text-blue-600 font-semibold">${formatNumber(m.nota_masuk)}</td>
      <td class="py-3 px-4 text-right text-emerald-600 font-semibold">${formatNumber(m.nota_keluar)}</td>
      <td class="py-3 px-4 text-right text-rose-500 font-semibold">${formatNumber(m.nota_cancel)}</td>
      <td class="py-3 px-4 text-right font-bold ${rate >= 90 ? 'text-emerald-600' : 'text-amber-600'}">${rate}%</td>
      <td class="py-3 px-4 text-right font-bold text-slate-900">${formatRupiah(m.omset)}</td>
      <td class="py-3 px-4 text-center btn-edit-only ${isEditMode ? '' : 'hidden'}">
        <button onclick="openEditMonthlyModal(${idx})" class="p-1 rounded-lg bg-blue-50 text-blue-600 hover:bg-blue-100 transition-all" title="Edit Bulan Ini">
          <i data-lucide="edit-3" class="w-3.5 h-3.5"></i>
        </button>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

// ================= CONTROLLER FUNCTIONS: TAB 1 (RINGKASAN & NOTA) =================

function setSingleRevenueMode(mode) {
  if (singleRevenueMode === mode) return;
  singleRevenueMode = mode;
  updateSingleRevenueControlButtons();
  renderMonthlyRevenueLineChart();
}

function setSingleRevenueChartType(type) {
  if (singleRevenueChartType === type) return;
  singleRevenueChartType = type;
  updateSingleRevenueControlButtons();
  renderMonthlyRevenueLineChart();
}

function updateSingleRevenueControlButtons() {
  const activeClass = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-blue-700 shadow-sm';
  const inactiveClass = 'px-2.5 py-1 font-semibold rounded-lg transition-all text-slate-600 hover:text-slate-900';
  const activeClassFlex = activeClass + ' flex items-center space-x-1';
  const inactiveClassFlex = inactiveClass + ' flex items-center space-x-1';

  const btnMonthly = document.getElementById('btnSingleRevModeMonthly');
  const btnCumul = document.getElementById('btnSingleRevModeCumulative');
  if (btnMonthly && btnCumul) {
    btnMonthly.className = singleRevenueMode === 'monthly' ? activeClass : inactiveClass;
    btnCumul.className = singleRevenueMode === 'cumulative' ? activeClass : inactiveClass;
  }

  const btnTypeLine = document.getElementById('btnSingleRevTypeLine');
  const btnTypeBar = document.getElementById('btnSingleRevTypeBar');
  if (btnTypeLine && btnTypeBar) {
    btnTypeLine.className = singleRevenueChartType === 'line' ? activeClassFlex : inactiveClassFlex;
    btnTypeBar.className = singleRevenueChartType === 'bar' ? activeClassFlex : inactiveClassFlex;
  }
}

function setDistMetric(metric) {
  if (distMetric === metric) return;
  distMetric = metric;
  updateDistControlButtons();
  renderMonthlyTicketsChart();
}

function setDistChartType(type) {
  if (distChartType === type) return;
  distChartType = type;
  updateDistControlButtons();
  renderMonthlyTicketsChart();
}

function updateDistControlButtons() {
  const activeClassEmerald = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-emerald-700 shadow-sm';
  const inactiveClass = 'px-2.5 py-1 font-semibold rounded-lg transition-all text-slate-600 hover:text-slate-900';
  const activeClassBlueFlex = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-blue-700 shadow-sm flex items-center space-x-1';
  const inactiveClassFlex = inactiveClass + ' flex items-center space-x-1';

  const metrics = ['all', 'selesai', 'masuk', 'cancel'];
  metrics.forEach(m => {
    const id = 'btnDistMetric' + m.charAt(0).toUpperCase() + m.slice(1);
    const btn = document.getElementById(id);
    if (btn) {
      btn.className = distMetric === m ? activeClassEmerald : inactiveClass;
    }
  });

  const btnTypeBar = document.getElementById('btnDistTypeBar');
  const btnTypeLine = document.getElementById('btnDistTypeLine');
  if (btnTypeBar && btnTypeLine) {
    btnTypeBar.className = distChartType === 'bar' ? activeClassBlueFlex : inactiveClassFlex;
    btnTypeLine.className = distChartType === 'line' ? activeClassBlueFlex : inactiveClassFlex;
  }

  // Update dynamic legend bar
  const legMasuk = document.getElementById('legendDistMasuk');
  const legSelesai = document.getElementById('legendDistSelesai');
  const legCancel = document.getElementById('legendDistCancel');

  if (legMasuk && legSelesai && legCancel) {
    if (distMetric === 'all') {
      legMasuk.style.display = 'inline-flex';
      legSelesai.style.display = 'inline-flex';
      legCancel.style.display = 'inline-flex';
    } else if (distMetric === 'masuk') {
      legMasuk.style.display = 'inline-flex';
      legSelesai.style.display = 'none';
      legCancel.style.display = 'none';
    } else if (distMetric === 'selesai') {
      legMasuk.style.display = 'none';
      legSelesai.style.display = 'inline-flex';
      legCancel.style.display = 'none';
    } else if (distMetric === 'cancel') {
      legMasuk.style.display = 'none';
      legSelesai.style.display = 'none';
      legCancel.style.display = 'inline-flex';
    }
  }
}

// Expose Tab 1 controllers to window
window.setSingleRevenueMode = setSingleRevenueMode;
window.setSingleRevenueChartType = setSingleRevenueChartType;
window.setDistMetric = setDistMetric;
window.setDistChartType = setDistChartType;

function renderKPICharts() {
  const summary = (appData.annual_summaries && appData.annual_summaries[String(currentYear)]) || {};
  const tKeluar = summary.total_nota_keluar || 0;
  const tCancel = summary.total_nota_cancel || 0;
  const tPending = Math.max(0, (summary.total_nota_masuk || 0) - tKeluar - tCancel);

  // 1. Doughnut Ratio Chart
  const ctxRatio = document.getElementById('chartTicketRatio');
  if (ctxRatio) {
    if (chartTicketRatioInstance) chartTicketRatioInstance.destroy();
    chartTicketRatioInstance = new Chart(ctxRatio, {
      type: 'doughnut',
      data: {
        labels: ['Selesai', 'Cancel', 'Dalam Proses'],
        datasets: [{
          data: [tKeluar, tCancel, tPending],
          backgroundColor: ['#10b981', '#f43f5e', '#3b82f6'],
          borderWidth: 2,
          borderColor: '#ffffff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '76%',
        plugins: {
          legend: { display: false }
        }
      }
    });
  }

  // 2. Monthly Ticket Distribution Chart
  updateDistControlButtons();
  renderMonthlyTicketsChart();

  // 3. Monthly Revenue Line/Bar Chart & Mini-Stats
  updateSingleRevenueControlButtons();
  renderMonthlyRevenueLineChart();
}

function renderMonthlyTicketsChart() {
  if (!appData) return;
  const ctxMonthly = document.getElementById('chartMonthlyTickets');
  if (!ctxMonthly) return;

  const months = (appData.monthly_data && appData.monthly_data[String(currentYear)]) || [];
  const labels = months.map(m => m.month.substring(0, 3));
  const dataMasuk = months.map(m => m.nota_masuk || 0);
  const dataKeluar = months.map(m => m.nota_keluar || 0);
  const dataCancel = months.map(m => m.nota_cancel || 0);

  const isLine = distChartType === 'line';

  let datasets = [];

  if (distMetric === 'all') {
    datasets = [
      {
        label: 'Nota Masuk',
        data: dataMasuk,
        backgroundColor: isLine ? 'rgba(59, 130, 246, 0.12)' : '#3b82f6',
        borderColor: '#3b82f6',
        borderWidth: isLine ? 2.5 : 0,
        fill: isLine,
        tension: 0.35,
        pointRadius: isLine ? 3.5 : 0,
        pointBackgroundColor: '#3b82f6',
        borderRadius: isLine ? 0 : 6
      },
      {
        label: 'Nota Selesai',
        data: dataKeluar,
        backgroundColor: isLine ? 'rgba(16, 185, 129, 0.12)' : '#10b981',
        borderColor: '#10b981',
        borderWidth: isLine ? 2.5 : 0,
        fill: isLine,
        tension: 0.35,
        pointRadius: isLine ? 3.5 : 0,
        pointBackgroundColor: '#10b981',
        borderRadius: isLine ? 0 : 6
      },
      {
        label: 'Nota Cancel',
        data: dataCancel,
        backgroundColor: isLine ? 'rgba(244, 63, 94, 0.12)' : '#f43f5e',
        borderColor: '#f43f5e',
        borderWidth: isLine ? 2.5 : 0,
        fill: isLine,
        tension: 0.35,
        pointRadius: isLine ? 3.5 : 0,
        pointBackgroundColor: '#f43f5e',
        borderRadius: isLine ? 0 : 6
      }
    ];
  } else if (distMetric === 'masuk') {
    datasets = [
      {
        label: 'Nota Masuk',
        data: dataMasuk,
        backgroundColor: isLine ? 'rgba(59, 130, 246, 0.2)' : '#3b82f6',
        borderColor: '#3b82f6',
        borderWidth: isLine ? 3 : 0,
        fill: isLine,
        tension: 0.35,
        pointRadius: isLine ? 4 : 0,
        pointBackgroundColor: '#3b82f6',
        borderRadius: isLine ? 0 : 6
      }
    ];
  } else if (distMetric === 'selesai') {
    datasets = [
      {
        label: 'Nota Selesai',
        data: dataKeluar,
        backgroundColor: isLine ? 'rgba(16, 185, 129, 0.2)' : '#10b981',
        borderColor: '#10b981',
        borderWidth: isLine ? 3 : 0,
        fill: isLine,
        tension: 0.35,
        pointRadius: isLine ? 4 : 0,
        pointBackgroundColor: '#10b981',
        borderRadius: isLine ? 0 : 6
      }
    ];
  } else if (distMetric === 'cancel') {
    datasets = [
      {
        label: 'Nota Cancel',
        data: dataCancel,
        backgroundColor: isLine ? 'rgba(244, 63, 94, 0.2)' : '#f43f5e',
        borderColor: '#f43f5e',
        borderWidth: isLine ? 3 : 0,
        fill: isLine,
        tension: 0.35,
        pointRadius: isLine ? 4 : 0,
        pointBackgroundColor: '#f43f5e',
        borderRadius: isLine ? 0 : 6
      }
    ];
  }

  if (chartMonthlyTicketsInstance) {
    chartMonthlyTicketsInstance.destroy();
  }

  chartMonthlyTicketsInstance = new Chart(ctxMonthly, {
    type: distChartType,
    data: {
      labels: labels,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f172a',
          titleColor: '#f8fafc',
          bodyColor: '#e2e8f0',
          borderColor: '#334155',
          borderWidth: 1,
          padding: 10,
          cornerRadius: 8,
          callbacks: {
            label: function(context) {
              return `${context.dataset.label}: ${formatNumber(context.raw)} nota`;
            }
          }
        }
      },
      scales: {
        x: { grid: { display: false } },
        y: { grid: { color: '#f1f5f9' }, beginAtZero: true }
      }
    }
  });
}

function renderMonthlyRevenueLineChart() {
  if (!appData) return;
  const summary = (appData.annual_summaries && appData.annual_summaries[String(currentYear)]) || {};
  const months = (appData.monthly_data && appData.monthly_data[String(currentYear)]) || [];

  // 1. Update Mini-Stats & Badge
  const badgeYear = document.getElementById('badgeChartYear');
  if (badgeYear) badgeYear.innerText = `Tahun ${currentYear}`;

  const labelTableYear = document.getElementById('labelTableYear');
  if (labelTableYear) labelTableYear.innerText = String(currentYear);

  let totalOmset = summary.total_omset;
  if ((totalOmset === undefined || totalOmset === null) && months.length) {
    totalOmset = months.reduce((acc, m) => acc + (m.omset || 0), 0);
  }
  const elTot = document.getElementById('chartYearTotalOmset');
  if (elTot) elTot.innerText = formatRupiah(totalOmset || 0);

  const avgOmset = summary.avg_monthly_omset || (months.length ? Math.round(totalOmset / months.length) : 0);
  const elAvg = document.getElementById('chartYearAvgOmset');
  if (elAvg) elAvg.innerText = formatRupiah(avgOmset || 0);

  let peakMonth = '-';
  let peakVal = 0;
  months.forEach(m => {
    if ((m.omset || 0) > peakVal) {
      peakVal = m.omset;
      peakMonth = m.month;
    }
  });
  const elPeak = document.getElementById('chartYearPeakOmset');
  if (elPeak) {
    elPeak.innerText = peakVal > 0 ? `${peakMonth} (${formatRupiahShort(peakVal).replace('+', '')})` : '-';
  }

  // 2. Render Chart (Line or Bar, Monthly or Cumulative)
  const ctxLine = document.getElementById('chartMonthlyRevenueLine');
  if (!ctxLine) return;

  if (chartMonthlyRevenueLineInstance) {
    chartMonthlyRevenueLineInstance.destroy();
  }

  let dataValues = [];
  if (singleRevenueMode === 'cumulative') {
    let runTotal = 0;
    dataValues = months.map(m => {
      runTotal += (m.omset || 0);
      return runTotal;
    });
  } else {
    dataValues = months.map(m => m.omset || 0);
  }

  const isLine = singleRevenueChartType === 'line';
  const ctx2d = ctxLine.getContext('2d');
  const gradient = ctx2d.createLinearGradient(0, 0, 0, 240);
  gradient.addColorStop(0, 'rgba(56, 189, 248, 0.35)');
  gradient.addColorStop(1, 'rgba(56, 189, 248, 0.0)');

  chartMonthlyRevenueLineInstance = new Chart(ctxLine, {
    type: singleRevenueChartType,
    data: {
      labels: months.map(m => m.month),
      datasets: [{
        label: `Omset Servis ${currentYear}${singleRevenueMode === 'cumulative' ? ' (Kumulatif YTD)' : ''}`,
        data: dataValues,
        borderColor: '#38bdf8',
        backgroundColor: isLine ? gradient : '#38bdf8',
        fill: isLine,
        tension: 0.35,
        borderWidth: isLine ? 3 : 0,
        borderRadius: isLine ? 0 : 6,
        pointRadius: isLine ? 4 : 0,
        pointHoverRadius: isLine ? 7 : 0,
        pointBackgroundColor: '#38bdf8',
        pointBorderColor: '#ffffff',
        pointBorderWidth: 2
      }]
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: 'rgba(15, 23, 42, 0.95)',
          titleColor: '#f8fafc',
          bodyColor: '#38bdf8',
          borderColor: 'rgba(56, 189, 248, 0.3)',
          borderWidth: 1,
          padding: 10,
          displayColors: false,
          callbacks: {
            title: function(items) {
              return (items && items[0] && items[0].label) || '';
            },
            label: function(context) {
              const m = months[context.dataIndex] || {};
              const lines = [
                `${singleRevenueMode === 'cumulative' ? 'Kumulatif' : 'Omset'}: ${formatRupiah(context.raw)}`
              ];
              if (singleRevenueMode === 'cumulative' && m.omset) {
                lines.push(`Bulan Ini: ${formatRupiah(m.omset)}`);
              }
              lines.push(`Nota Selesai: ${formatNumber(m.nota_keluar || 0)} tiket`);
              return lines;
            }
          }
        }
      },
      scales: {
        x: {
          grid: { color: 'rgba(255, 255, 255, 0.05)' },
          ticks: {
            color: '#94a3b8',
            font: { size: 11, weight: '600' }
          }
        },
        y: {
          beginAtZero: true,
          grid: { color: 'rgba(255, 255, 255, 0.08)' },
          ticks: {
            color: '#94a3b8',
            font: { size: 11 },
            callback: function(val) {
              if (val >= 1000000000) return 'Rp ' + (val / 1000000000).toFixed(1) + ' M';
              return (val / 1000000).toFixed(0) + ' Jt';
            }
          }
        }
      }
    }
  });
}

// ================= TAB 2: OMSET & KOMPARASI MULTI-TAHUN =================
function changeOmsetGrowthPeriod(period) {
  selectedOmsetGrowthPeriod = String(period || '2');

  const sel = document.getElementById('selectGrowthOmsetPeriod');
  if (sel && sel.value !== selectedOmsetGrowthPeriod) {
    sel.value = selectedOmsetGrowthPeriod;
  }

  const s26 = (appData && appData.annual_summaries && appData.annual_summaries['2026']) || {};
  let pct = 0;
  let diff = 0;
  let baseYear = 2026 - parseInt(selectedOmsetGrowthPeriod);
  let subtext = '';

  const sComps = (s26 && s26.growth_omset_comparisons) || (appData && appData.growth_omset_comparisons);
  if (sComps && sComps[selectedOmsetGrowthPeriod]) {
    const comp = sComps[selectedOmsetGrowthPeriod];
    pct = comp.percent !== undefined ? comp.percent : 0;
    diff = comp.diff_omset !== undefined ? comp.diff_omset : 0;
    baseYear = comp.base_year || baseYear;
    subtext = `Lonjakan performa finansial ${formatRupiahShort(diff)} dibanding ${selectedOmsetGrowthPeriod} tahun lalu (${baseYear}).`;
  } else {
    const sBase = (appData && appData.annual_summaries && appData.annual_summaries[String(baseYear)]) || {};
    const o26 = Number(s26.total_omset) || 0;
    const oBase = Number(sBase.total_omset) || 0;

    diff = o26 - oBase;
    if (oBase > 0) {
      pct = Math.round((diff / oBase) * 1000) / 10;
    }
    subtext = `Lonjakan performa finansial ${formatRupiahShort(diff)} dibanding ${selectedOmsetGrowthPeriod} tahun lalu (${baseYear}).`;
  }

  const elG2 = document.getElementById('statGrowthOmsetTwoYears');
  if (elG2) {
    elG2.innerText = (pct >= 0 ? '+' : '') + pct + '%';
  }

  const elDiff = document.getElementById('statGrowthOmsetDiff');
  if (elDiff) {
    elDiff.innerText = formatRupiahShort(diff);
  }

  const elSub = document.getElementById('statGrowthOmsetSubtext');
  if (elSub) {
    elSub.innerText = subtext;
  }
}
window.changeOmsetGrowthPeriod = changeOmsetGrowthPeriod;

function changeNotaGrowthPeriod(period) {
  selectedNotaGrowthPeriod = String(period || '2');

  const sel = document.getElementById('selectGrowthNotaPeriod');
  if (sel && sel.value !== selectedNotaGrowthPeriod) {
    sel.value = selectedNotaGrowthPeriod;
  }

  const s26 = (appData && appData.annual_summaries && appData.annual_summaries['2026']) || {};
  let pct = 0;
  let diff = 0;
  let baseYear = 2026 - parseInt(selectedNotaGrowthPeriod);
  let subtext = '';

  const sComps = (s26 && s26.growth_nota_comparisons) || (appData && appData.growth_nota_comparisons);
  if (sComps && sComps[selectedNotaGrowthPeriod]) {
    const comp = sComps[selectedNotaGrowthPeriod];
    pct = comp.percent !== undefined ? comp.percent : (comp.growth_percent !== undefined ? comp.growth_percent : 0);
    diff = comp.diff_nota !== undefined ? comp.diff_nota : 0;
    baseYear = comp.base_year || baseYear;
    subtext = `Kenaikan +${formatNumber(Math.abs(diff))} nota selesai dibanding ${selectedNotaGrowthPeriod} tahun lalu (${baseYear}).`;
  } else {
    const sBase = (appData && appData.annual_summaries && appData.annual_summaries[String(baseYear)]) || {};
    const n26 = Number(s26.total_nota_keluar) || 0;
    const nBase = Number(sBase.total_nota_keluar) || 0;

    diff = n26 - nBase;
    if (nBase > 0) {
      pct = Math.round((diff / nBase) * 1000) / 10;
    }
    subtext = `Kenaikan +${formatNumber(Math.abs(diff))} nota selesai dibanding ${selectedNotaGrowthPeriod} tahun lalu (${baseYear}).`;
  }

  const elGN = document.getElementById('statGrowthNotaMulti');
  if (elGN) {
    elGN.innerText = (pct >= 0 ? '+' : '') + pct + '%';
  }

  const elDiff = document.getElementById('statGrowthNotaDiff');
  if (elDiff) {
    elDiff.innerText = (diff >= 0 ? '+' : '') + formatNumber(diff) + ' nota';
  }

  const elSub = document.getElementById('statGrowthNotaSubtext');
  if (elSub) {
    elSub.innerText = subtext;
  }
}
window.changeNotaGrowthPeriod = changeNotaGrowthPeriod;

function renderMultiYearView() {
  const s26 = (appData.annual_summaries && appData.annual_summaries['2026']) || {};
  const g1 = s26.growth_omset_vs_last_year || 0;

  const elG1 = document.getElementById('statGrowthOmsetLastYear');
  if (elG1) elG1.innerText = (g1 >= 0 ? '+' : '') + g1 + '%';

  // Sinkronkan kedua kartu dropdown periode
  changeOmsetGrowthPeriod(selectedOmsetGrowthPeriod);
  changeNotaGrowthPeriod(selectedNotaGrowthPeriod);

  renderMultiYearCharts();
}

// ================= CONTROLLER FUNCTIONS: OMSET & TIKET MULTI-TAHUN =================

function setRevenueMode(mode) {
  if (revenueMode === mode) return;
  revenueMode = mode;
  updateRevenueControlButtons();
  renderRevenueMultiYearChart();
}

function setRevenueChartType(type) {
  if (revenueChartType === type) return;
  revenueChartType = type;
  updateRevenueControlButtons();
  renderRevenueMultiYearChart();
}

function setRevenueYearPreset(preset) {
  if (revenueYearPreset === preset) return;
  revenueYearPreset = preset;
  updateRevenueControlButtons();
  renderRevenueMultiYearChart();
}

function updateRevenueControlButtons() {
  const activeClass = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-blue-700 shadow-sm';
  const inactiveClass = 'px-2.5 py-1 font-semibold rounded-lg transition-all text-slate-600 hover:text-slate-900';
  const activeClassFlex = activeClass + ' flex items-center space-x-1';
  const inactiveClassFlex = inactiveClass + ' flex items-center space-x-1';

  const btnMonthly = document.getElementById('btnRevModeMonthly');
  const btnCumul = document.getElementById('btnRevModeCumulative');
  if (btnMonthly && btnCumul) {
    btnMonthly.className = revenueMode === 'monthly' ? activeClass : inactiveClass;
    btnCumul.className = revenueMode === 'cumulative' ? activeClass : inactiveClass;
  }

  const btnTypeLine = document.getElementById('btnRevTypeLine');
  const btnTypeBar = document.getElementById('btnRevTypeBar');
  if (btnTypeLine && btnTypeBar) {
    btnTypeLine.className = revenueChartType === 'line' ? activeClassFlex : inactiveClassFlex;
    btnTypeBar.className = revenueChartType === 'bar' ? activeClassFlex : inactiveClassFlex;
  }

  const btnPresetAll = document.getElementById('btnRevPresetAll');
  const btnPreset3yr = document.getElementById('btnRevPreset3yr');
  if (btnPresetAll && btnPreset3yr) {
    btnPresetAll.className = revenueYearPreset === 'all' ? activeClass : inactiveClass;
    btnPreset3yr.className = revenueYearPreset === '3yr' ? activeClass : inactiveClass;
  }

  const revExtras = document.querySelectorAll('.legend-rev-extra');
  revExtras.forEach(el => {
    el.style.display = revenueYearPreset === 'all' ? 'inline-flex' : 'none';
  });
}

function setTicketMetric(metric) {
  if (ticketMetric === metric) return;
  ticketMetric = metric;
  updateTicketControlButtons();
  renderTicketsMultiYearChart();
}

function setTicketChartType(type) {
  if (ticketChartType === type) return;
  ticketChartType = type;
  updateTicketControlButtons();
  renderTicketsMultiYearChart();
}

function setTicketYearPreset(preset) {
  if (ticketYearPreset === preset) return;
  ticketYearPreset = preset;
  updateTicketControlButtons();
  renderTicketsMultiYearChart();
}

function updateTicketControlButtons() {
  const activeClassEmerald = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-emerald-700 shadow-sm';
  const inactiveClass = 'px-2.5 py-1 font-semibold rounded-lg transition-all text-slate-600 hover:text-slate-900';
  const activeClassBlueFlex = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-blue-700 shadow-sm flex items-center space-x-1';
  const inactiveClassFlex = inactiveClass + ' flex items-center space-x-1';
  const activeClassBlue = 'px-2.5 py-1 font-bold rounded-lg transition-all bg-white text-blue-700 shadow-sm';

  const metrics = ['selesai', 'masuk', 'cancel', 'rate'];
  metrics.forEach(m => {
    const id = 'btnTktMetric' + m.charAt(0).toUpperCase() + m.slice(1);
    const btn = document.getElementById(id);
    if (btn) {
      btn.className = ticketMetric === m ? activeClassEmerald : inactiveClass;
    }
  });

  const btnTypeLine = document.getElementById('btnTktTypeLine');
  const btnTypeBar = document.getElementById('btnTktTypeBar');
  if (btnTypeLine && btnTypeBar) {
    btnTypeLine.className = ticketChartType === 'line' ? activeClassBlueFlex : inactiveClassFlex;
    btnTypeBar.className = ticketChartType === 'bar' ? activeClassBlueFlex : inactiveClassFlex;
  }

  const presets = ['all', '3yr', 'current'];
  presets.forEach(p => {
    const id = p === 'all' ? 'btnTktPresetAll' : (p === '3yr' ? 'btnTktPreset3yr' : 'btnTktPresetCurrent');
    const btn = document.getElementById(id);
    if (btn) {
      btn.className = ticketYearPreset === p ? activeClassBlue : inactiveClass;
    }
  });

  const legendContainer = document.getElementById('ticketChartLegend');
  if (legendContainer) {
    const tktExtras = legendContainer.querySelectorAll('.legend-tkt-extra');
    const allSpans = legendContainer.querySelectorAll('span.flex.items-center');
    if (ticketYearPreset === 'current') {
      allSpans.forEach(span => {
        const text = span.textContent.trim();
        span.style.display = text.includes(String(currentYear)) ? 'inline-flex' : 'none';
      });
    } else if (ticketYearPreset === '3yr') {
      allSpans.forEach(span => {
        const text = span.textContent.trim();
        const y = parseInt(text);
        if (!isNaN(y)) {
          span.style.display = y >= 2024 ? 'inline-flex' : 'none';
        }
      });
      tktExtras.forEach(el => el.style.display = 'none');
    } else {
      allSpans.forEach(span => span.style.display = 'inline-flex');
      tktExtras.forEach(el => el.style.display = 'inline-flex');
    }
  }
}

// Expose controls to window
window.setRevenueMode = setRevenueMode;
window.setRevenueChartType = setRevenueChartType;
window.setRevenueYearPreset = setRevenueYearPreset;
window.setTicketMetric = setTicketMetric;
window.setTicketChartType = setTicketChartType;
window.setTicketYearPreset = setTicketYearPreset;

function renderRevenueMultiYearChart() {
  if (!appData) return;
  const ctxRev = document.getElementById('chartRevenueMultiYear');
  if (!ctxRev) return;

  const labels = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Ags", "Sep", "Okt", "Nov", "Des"];
  const yearConfigs = [
    { year: 2026, color: '#2563eb', bg: 'rgba(37, 99, 235, 0.12)', borderDash: [], borderWidth: 3, pointRadius: 4 },
    { year: 2025, color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.1)', borderDash: [5, 4], borderWidth: 2.5, pointRadius: 3.5 },
    { year: 2024, color: '#10b981', bg: 'rgba(16, 185, 129, 0.1)', borderDash: [4, 4], borderWidth: 2, pointRadius: 3 },
    { year: 2023, color: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.1)', borderDash: [3, 3], borderWidth: 2, pointRadius: 2.5 },
    { year: 2022, color: '#ec4899', bg: 'rgba(236, 72, 153, 0.1)', borderDash: [2, 2], borderWidth: 1.8, pointRadius: 2.5 },
    { year: 2021, color: '#64748b', bg: 'rgba(100, 116, 139, 0.1)', borderDash: [], borderWidth: 1.5, pointRadius: 2 }
  ];

  const activeConfigs = revenueYearPreset === '3yr' 
    ? yearConfigs.filter(cfg => cfg.year >= 2024) 
    : yearConfigs;

  const isLine = revenueChartType === 'line';
  const datasets = activeConfigs.map(cfg => {
    const monthlyList = (appData.monthly_data && appData.monthly_data[String(cfg.year)]) || [];
    let dataValues = [];

    if (revenueMode === 'cumulative') {
      let runTotal = 0;
      dataValues = monthlyList.map(m => {
        runTotal += (m && m.omset ? m.omset : 0);
        return runTotal;
      });
    } else {
      dataValues = monthlyList.map(m => (m && m.omset ? m.omset : 0));
    }

    return {
      label: `Omset ${cfg.year}${revenueMode === 'cumulative' ? ' (YTD)' : ''}`,
      data: dataValues,
      borderColor: cfg.color,
      backgroundColor: isLine ? (cfg.year === 2026 ? cfg.bg : 'transparent') : cfg.color,
      fill: isLine && cfg.year === 2026,
      tension: 0.35,
      borderWidth: isLine ? cfg.borderWidth : 0,
      borderDash: isLine ? cfg.borderDash : [],
      pointRadius: isLine ? cfg.pointRadius : 0,
      pointBackgroundColor: cfg.color,
      borderRadius: isLine ? 0 : 4
    };
  });

  if (chartRevenueMultiYearInstance) {
    chartRevenueMultiYearInstance.destroy();
  }

  chartRevenueMultiYearInstance = new Chart(ctxRev, {
    type: revenueChartType,
    data: {
      labels: labels,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f172a',
          titleColor: '#f8fafc',
          bodyColor: '#e2e8f0',
          borderColor: '#334155',
          borderWidth: 1,
          padding: 10,
          cornerRadius: 8,
          callbacks: {
            label: function(ctx) {
              return `${ctx.dataset.label}: ${formatRupiah(ctx.raw)}`;
            }
          }
        }
      },
      scales: {
        x: { 
          grid: { display: false },
          ticks: { font: { size: 11 } }
        },
        y: {
          grid: { color: '#f1f5f9' },
          ticks: {
            font: { size: 11 },
            callback: function(val) {
              if (val >= 1000000000) return 'Rp ' + (val / 1000000000).toFixed(1) + ' M';
              return 'Rp ' + (val / 1000000).toFixed(0) + ' Jt';
            }
          }
        }
      }
    }
  });
}

function renderTicketsMultiYearChart() {
  if (!appData) return;
  const ctxTkt = document.getElementById('chartTicketsMultiYear');
  if (!ctxTkt) return;

  const labels = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Ags", "Sep", "Okt", "Nov", "Des"];
  const curStr = String(currentYear);
  const sCurr = (appData.annual_summaries && appData.annual_summaries[curStr]) || {};
  const mCurr = (appData.monthly_data && appData.monthly_data[curStr]) || [];

  // Update year badge in Mini KPI
  document.querySelectorAll('.ticket-kpi-year').forEach(el => {
    el.innerText = curStr;
  });

  // Calculate Mini KPIs based on active metric & active year
  let kpiTotalText = '0';
  let kpiAvgText = '0';
  let kpiPeakText = '-';
  const completionRateVal = sCurr.completion_rate !== undefined ? sCurr.completion_rate : 94.6;

  const monthsShort = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Ags", "Sep", "Okt", "Nov", "Des"];
  let peakVal = -1;
  let peakMonth = '-';

  if (ticketMetric === 'selesai') {
    const total = sCurr.total_nota_keluar || mCurr.reduce((acc, m) => acc + (m.nota_keluar || 0), 0);
    kpiTotalText = formatNumber(total) + ' Nota';
    kpiAvgText = formatNumber(Math.round(total / 12)) + ' / Bln';
    mCurr.forEach((m, idx) => {
      const v = m.nota_keluar || 0;
      if (v > peakVal) { peakVal = v; peakMonth = monthsShort[idx]; }
    });
    kpiPeakText = `${peakMonth} (${formatNumber(peakVal)})`;
  } else if (ticketMetric === 'masuk') {
    const total = sCurr.total_nota_masuk || mCurr.reduce((acc, m) => acc + (m.nota_masuk || 0), 0);
    kpiTotalText = formatNumber(total) + ' Nota';
    kpiAvgText = formatNumber(Math.round(total / 12)) + ' / Bln';
    mCurr.forEach((m, idx) => {
      const v = m.nota_masuk || 0;
      if (v > peakVal) { peakVal = v; peakMonth = monthsShort[idx]; }
    });
    kpiPeakText = `${peakMonth} (${formatNumber(peakVal)})`;
  } else if (ticketMetric === 'cancel') {
    const total = sCurr.total_nota_cancel || mCurr.reduce((acc, m) => acc + (m.nota_cancel || 0), 0);
    kpiTotalText = formatNumber(total) + ' Nota';
    kpiAvgText = formatNumber(Math.round(total / 12)) + ' / Bln';
    mCurr.forEach((m, idx) => {
      const v = m.nota_cancel || 0;
      if (v > peakVal) { peakVal = v; peakMonth = monthsShort[idx]; }
    });
    kpiPeakText = `${peakMonth} (${formatNumber(peakVal)})`;
  } else if (ticketMetric === 'rate') {
    kpiTotalText = `${completionRateVal}%`;
    kpiAvgText = `${completionRateVal}%`;
    mCurr.forEach((m, idx) => {
      const r = m.nota_masuk > 0 ? (m.nota_keluar / m.nota_masuk) * 100 : 0;
      if (r > peakVal) { peakVal = r; peakMonth = monthsShort[idx]; }
    });
    kpiPeakText = `${peakMonth} (${peakVal.toFixed(1)}%)`;
  }

  const elTot = document.getElementById('ticketKpiTotal');
  if (elTot) elTot.innerText = kpiTotalText;
  const elAvg = document.getElementById('ticketKpiAvg');
  if (elAvg) elAvg.innerText = kpiAvgText;
  const elPeak = document.getElementById('ticketKpiPeak');
  if (elPeak) elPeak.innerText = kpiPeakText;
  const elRate = document.getElementById('ticketKpiRate');
  if (elRate) elRate.innerText = `${completionRateVal}%`;

  // Datasets
  const metricLabels = {
    'selesai': 'Nota Selesai',
    'masuk': 'Nota Masuk',
    'cancel': 'Nota Cancel',
    'rate': 'Success Rate %'
  };

  const yearConfigs = [
    { year: 2026, color: '#2563eb', bg: 'rgba(37, 99, 235, 0.12)', borderDash: [], borderWidth: 3, pointRadius: 4 },
    { year: 2025, color: '#f59e0b', bg: 'rgba(245, 158, 11, 0.1)', borderDash: [5, 4], borderWidth: 2.5, pointRadius: 3.5 },
    { year: 2024, color: '#10b981', bg: 'rgba(16, 185, 129, 0.1)', borderDash: [4, 4], borderWidth: 2, pointRadius: 3 },
    { year: 2023, color: '#8b5cf6', bg: 'rgba(139, 92, 246, 0.1)', borderDash: [3, 3], borderWidth: 2, pointRadius: 2.5 },
    { year: 2022, color: '#ec4899', bg: 'rgba(236, 72, 153, 0.1)', borderDash: [2, 2], borderWidth: 1.8, pointRadius: 2.5 },
    { year: 2021, color: '#64748b', bg: 'rgba(100, 116, 139, 0.1)', borderDash: [], borderWidth: 1.5, pointRadius: 2 }
  ];

  let activeConfigs = yearConfigs;
  if (ticketYearPreset === 'current') {
    activeConfigs = yearConfigs.filter(cfg => cfg.year === currentYear);
    if (activeConfigs.length === 0) activeConfigs = [yearConfigs[0]];
  } else if (ticketYearPreset === '3yr') {
    activeConfigs = yearConfigs.filter(cfg => cfg.year >= 2024);
  }

  const isLine = ticketChartType === 'line';
  const datasets = activeConfigs.map(cfg => {
    const monthlyList = (appData.monthly_data && appData.monthly_data[String(cfg.year)]) || [];
    let dataValues = [];

    if (ticketMetric === 'selesai') {
      dataValues = monthlyList.map(m => (m && m.nota_keluar !== undefined ? m.nota_keluar : 0));
    } else if (ticketMetric === 'masuk') {
      dataValues = monthlyList.map(m => (m && m.nota_masuk !== undefined ? m.nota_masuk : 0));
    } else if (ticketMetric === 'cancel') {
      dataValues = monthlyList.map(m => (m && m.nota_cancel !== undefined ? m.nota_cancel : 0));
    } else if (ticketMetric === 'rate') {
      dataValues = monthlyList.map(m => {
        if (!m || !m.nota_masuk) return 0;
        return Number(((m.nota_keluar / m.nota_masuk) * 100).toFixed(1));
      });
    }

    return {
      label: `${metricLabels[ticketMetric]} ${cfg.year}`,
      data: dataValues,
      borderColor: cfg.color,
      backgroundColor: isLine ? (cfg.year === currentYear ? cfg.bg : 'transparent') : cfg.color,
      fill: isLine && cfg.year === currentYear,
      tension: 0.35,
      borderWidth: isLine ? cfg.borderWidth : 0,
      borderDash: isLine ? cfg.borderDash : [],
      pointRadius: isLine ? cfg.pointRadius : 0,
      pointBackgroundColor: cfg.color,
      borderRadius: isLine ? 0 : 4
    };
  });

  if (chartTicketsMultiYearInstance) {
    chartTicketsMultiYearInstance.destroy();
  }

  chartTicketsMultiYearInstance = new Chart(ctxTkt, {
    type: ticketChartType,
    data: {
      labels: labels,
      datasets: datasets
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      interaction: {
        mode: 'index',
        intersect: false
      },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: '#0f172a',
          titleColor: '#f8fafc',
          bodyColor: '#e2e8f0',
          borderColor: '#334155',
          borderWidth: 1,
          padding: 10,
          cornerRadius: 8,
          callbacks: {
            label: function(ctx) {
              const val = ctx.raw;
              if (ticketMetric === 'rate') {
                return `${ctx.dataset.label}: ${val}%`;
              }
              return `${ctx.dataset.label}: ${formatNumber(val)} nota`;
            }
          }
        }
      },
      scales: {
        x: { 
          grid: { display: false },
          ticks: { font: { size: 11 } }
        },
        y: {
          grid: { color: '#f1f5f9' },
          beginAtZero: true,
          ticks: {
            font: { size: 11 },
            callback: function(val) {
              if (ticketMetric === 'rate') return val + '%';
              return formatNumber(val);
            }
          }
        }
      }
    }
  });
}

function renderMultiYearCharts() {
  updateRevenueControlButtons();
  renderRevenueMultiYearChart();
  updateTicketControlButtons();
  renderTicketsMultiYearChart();
}

// ================= TAB 3: DIVISI CCTV =================
function renderProjectsView() {
  if (!appData) return;
  const pDiv = appData.cctv_division || appData.project_division || {};
  const kpi = pDiv.kpi || {};
  const projects = pDiv.projects || [];

  // 1. Jumlah Project CCTV (Metric 1)
  const elTotPrj = document.getElementById('statProjTotalProjects');
  if (elTotPrj) elTotPrj.innerText = kpi.total_projects ?? (projects.length || 0);

  const elBreakdown = document.getElementById('statProjTotalProjectsBreakdown');
  if (elBreakdown) {
    elBreakdown.innerText = projects.length > 0
      ? `${projects.length} project CCTV aktif terdata`
      : 'Belum ada project CCTV aktif';
  }

  // 2. Total Nilai Project (Metric 2)
  const totalVal = kpi.total_nilai_project ?? kpi.total_contract_value ?? 0;
  const elVal = document.getElementById('statProjContractValue');
  if (elVal) elVal.innerText = formatRupiah(totalVal);

  // 3. Omset Jasa yang Didapatkan (Metric 3)
  const totalOmset = kpi.total_omset_jasa ?? kpi.total_tech_omset ?? 0;
  const elTechOmset = document.getElementById('statProjTechOmset');
  if (elTechOmset) elTechOmset.innerText = formatRupiah(totalOmset);

  // 4. % Kontribusi Omset Jasa dari Total Omset Teknisi Tahun Ini (Metric 4)
  const elPct = document.getElementById('statProjTechOmsetPct');
  if (elPct) elPct.innerText = `${kpi.pct_tech_omset_contribution || 0}%`;

  const elPctBar = document.getElementById('statProjTechOmsetBar');
  if (elPctBar) {
    const pct = Math.min(100, Math.max(0, kpi.pct_tech_omset_contribution || 0));
    elPctBar.style.width = `${pct}%`;
  }

  const elTotTechAnnual = document.getElementById('statProjTotalTechAnnual');
  if (elTotTechAnnual) elTotTechAnnual.innerText = formatRupiah(kpi.total_techs_annual_omset || 0);

  const elStoreOmsetPct = document.getElementById('statProjStoreOmsetPct');
  if (elStoreOmsetPct) elStoreOmsetPct.innerText = `${kpi.pct_store_omset_contribution || 0}%`;

  // Badges for Donut Chart
  const elBPrj = document.getElementById('badgeProjectVal');
  if (elBPrj) elBPrj.innerText = formatRupiahShort(totalVal);

  const elBCont = document.getElementById('badgeContinueVal');
  if (elBCont) elBCont.innerText = formatRupiahShort(totalOmset);

  // Badges Kategori Project (PC & LAPTOP vs CCTV & JARINGAN)
  const catTotals = kpi.category_totals || {};
  const pcTotals = catTotals['PC & LAPTOP'] || { total_nilai_project: 0, omset_jasa: 0 };
  const cctvTotals = catTotals['CCTV & JARINGAN'] || { total_nilai_project: 0, omset_jasa: 0 };

  const elPcV = document.getElementById('badgePcLaptopVal');
  if (elPcV) elPcV.innerText = formatRupiahShort(pcTotals.total_nilai_project);
  const elPcO = document.getElementById('badgePcLaptopOmset');
  if (elPcO) elPcO.innerText = `Jasa: ${formatRupiahShort(pcTotals.omset_jasa)}`;

  const elCctvV = document.getElementById('badgeCctvVal');
  if (elCctvV) elCctvV.innerText = formatRupiahShort(cctvTotals.total_nilai_project);
  const elCctvO = document.getElementById('badgeCctvOmset');
  if (elCctvO) elCctvO.innerText = `Jasa: ${formatRupiahShort(cctvTotals.omset_jasa)}`;

  // Update Dynamic Month Options for Chart Comparison
  const elChartMonth = document.getElementById('selectChartComparisonMonth');
  if (elChartMonth) {
    const prevVal = elChartMonth.value || selectedChartComparisonMonth;
    const availMonths = [];
    INDO_MONTHS.forEach(m => {
      if (projects.some(p => (p.bulan || getIndonesianMonth(p.tanggal)) === m)) {
        availMonths.push(m);
      }
    });

    let opts = `<option value="all_months">Semua Bulan (Per Bulan)</option><option value="total_accumulated">Akumulasi Total</option>`;
    availMonths.forEach(m => {
      opts += `<option value="${m}">Bulan: ${m}</option>`;
    });
    elChartMonth.innerHTML = opts;
    if (availMonths.includes(prevVal) || prevVal === 'all_months' || prevVal === 'total_accumulated') {
      elChartMonth.value = prevVal;
      selectedChartComparisonMonth = prevVal;
    } else {
      elChartMonth.value = 'all_months';
      selectedChartComparisonMonth = 'all_months';
    }
  }

  // Render Projects Table
  renderProjectsTable(projects);

  // Render Interactive Charts
  renderProjectCharts();

  if (isEditMode) {
    document.querySelectorAll('.btn-edit-only').forEach(el => el.classList.remove('hidden'));
  } else {
    document.querySelectorAll('.btn-edit-only').forEach(el => el.classList.add('hidden'));
  }
}

function normalizeProjectCategory(name) {
  if (!name) return 'CCTV & JARINGAN';
  const lower = String(name).trim().toLowerCase();
  if (lower.includes('pc') || lower.includes('laptop') || lower.includes('komputer')) {
    return 'PC & LAPTOP';
  }
  return 'CCTV & JARINGAN';
}

let selectedProjectMonth = 'All';
let selectedProjectCategory = 'All';
let selectedChartComparisonMonth = 'all_months';

function onFilterCategoryChange(val) {
  selectedProjectCategory = val || 'All';
  renderProjectsView();
}

function onChartComparisonMonthChange(val) {
  selectedChartComparisonMonth = val || 'all_months';
  renderProjectCharts();
}

const INDO_MONTHS = [
  "Januari", "Februari", "Maret", "April", "Mei", "Juni",
  "Juli", "Agustus", "September", "Oktober", "November", "Desember"
];

function getIndonesianMonth(dateStr) {
  if (!dateStr) return '';
  try {
    const cleaned = String(dateStr).trim().split('T')[0].split(' ')[0];
    const parts = cleaned.split(/[-/.]/);
    let m = null;
    if (parts.length >= 2) {
      m = parseInt(parts[1]);
    }
    if (m && m >= 1 && m <= 12) {
      return INDO_MONTHS[m - 1];
    }
  } catch (e) {}
  return '';
}

function formatTanggalIndo(dateStr) {
  if (!dateStr) return '-';
  try {
    const cleaned = String(dateStr).trim().split('T')[0].split(' ')[0];
    const parts = cleaned.split(/[-/.]/);
    if (parts.length === 3) {
      let y, m, d;
      if (parts[0].length === 4) {
        y = parseInt(parts[0]);
        m = parseInt(parts[1]) - 1;
        d = parseInt(parts[2]);
      } else {
        d = parseInt(parts[0]);
        m = parseInt(parts[1]) - 1;
        y = parseInt(parts[2]);
      }
      const shortM = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Ags", "Sep", "Okt", "Nov", "Des"];
      if (!isNaN(d) && !isNaN(m) && m >= 0 && m < 12 && !isNaN(y)) {
        return `${String(d).padStart(2, '0')} ${shortM[m]} ${y}`;
      }
    }
  } catch (e) {}
  return String(dateStr);
}

function onProjectDateChange(val) {
  const pPrev = document.getElementById('prjDatePreview');
  if (!pPrev) return;
  if (!val) {
    pPrev.innerText = '';
    return;
  }
  const mName = getIndonesianMonth(val);
  const formatted = formatTanggalIndo(val);
  pPrev.innerText = mName ? `📅 ${formatted} (Bulan: ${mName})` : `📅 ${formatted}`;
}

function onFilterMonthChange(val) {
  selectedProjectMonth = val || 'All';
  renderProjectsView();
}

function renderProjectsTable(projects) {
  const tbody = document.getElementById('tbodyProjectsList');
  if (!tbody) return;

  tbody.innerHTML = '';
  let filtered = projects;

  // Filter Bulan
  if (selectedProjectMonth && selectedProjectMonth !== 'All') {
    filtered = filtered.filter(p => (p.bulan || getIndonesianMonth(p.tanggal)) === selectedProjectMonth);
  }

  // Filter Kategori Project (HANYA 2 PILIHAN)
  if (selectedProjectCategory && selectedProjectCategory !== 'All') {
    filtered = filtered.filter(p => normalizeProjectCategory(p.nama_project || p.client_name) === selectedProjectCategory);
  }

  // Filter Search Query
  if (projectSearchQuery) {
    const q = projectSearchQuery.toLowerCase();
    filtered = filtered.filter(p => 
      (p.nama_project || p.client_name || '').toLowerCase().includes(q) ||
      (p.tanggal || '').toLowerCase().includes(q) ||
      (p.bulan || '').toLowerCase().includes(q) ||
      (p.id || '').toLowerCase().includes(q)
    );
  }

  if (filtered.length === 0) {
    tbody.innerHTML = `
      <tr>
        <td colspan="7" class="py-8 text-center text-slate-400">
          <i data-lucide="video-off" class="w-8 h-8 mx-auto mb-2 opacity-40"></i>
          <div>Tidak ada data project CCTV yang sesuai dengan filter pencarian / bulan / kategori.</div>
        </td>
      </tr>
    `;
    const elFootNilai = document.getElementById('tfootTotalNilai');
    if (elFootNilai) elFootNilai.innerText = 'Rp 0';
    const elFootOmset = document.getElementById('tfootTotalOmset');
    if (elFootOmset) elFootOmset.innerText = 'Rp 0';
    const elFootRatio = document.getElementById('tfootRatio');
    if (elFootRatio) elFootRatio.innerText = '-';
    if (window.lucide) lucide.createIcons();
    return;
  }

  let sumNilai = 0;
  let sumOmset = 0;

  filtered.forEach((p, idx) => {
    const prjCat = normalizeProjectCategory(p.nama_project || p.client_name);
    const catBadge = prjCat === 'PC & LAPTOP'
      ? `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-blue-50 text-blue-700 border border-blue-200">PC & LAPTOP</span>`
      : `<span class="px-2 py-0.5 rounded text-[10px] font-bold bg-emerald-50 text-emerald-700 border border-emerald-200">CCTV & JARINGAN</span>`;
    const totalVal = p.total_nilai_project ?? p.contract_value ?? 0;
    const omsetVal = p.omset_jasa ?? p.tech_omset ?? 0;
    const ratio = totalVal > 0 ? ((omsetVal / totalVal) * 100).toFixed(1) + '%' : '0%';
    const tglIndo = formatTanggalIndo(p.tanggal);
    const bulanBadge = p.bulan || getIndonesianMonth(p.tanggal) || '-';

    sumNilai += totalVal;
    sumOmset += omsetVal;

    const tr = document.createElement('tr');
    tr.className = 'hover:bg-slate-50 transition-colors';
    tr.innerHTML = `
      <td class="py-3 px-4 text-center font-bold text-slate-400">${idx + 1}</td>
      <td class="py-3 px-4 whitespace-nowrap">
        <div class="font-bold text-slate-800">${tglIndo}</div>
        <span class="text-[10px] text-emerald-700 bg-emerald-50 px-1.5 py-0.5 rounded font-semibold inline-block mt-0.5 border border-emerald-200/60">
          ${bulanBadge}
        </span>
      </td>
      <td class="py-3 px-4 font-bold text-slate-900">
        <div class="flex items-center space-x-2">
          ${catBadge}
          <span class="text-[10px] text-slate-400 font-mono">${p.id || `CCTV-${idx+1}`}</span>
        </div>
      </td>
      <td class="py-3 px-4 text-right font-bold text-emerald-700 whitespace-nowrap">
        ${formatRupiah(totalVal)}
      </td>
      <td class="py-3 px-4 text-right font-bold text-amber-700 whitespace-nowrap">
        ${formatRupiah(omsetVal)}
      </td>
      <td class="py-3 px-4 text-center whitespace-nowrap">
        <span class="px-2.5 py-1 rounded-full text-[10px] font-bold bg-amber-50 text-amber-700 border border-amber-200">
          ${ratio}
        </span>
      </td>
      <td class="py-3 px-4 text-center btn-edit-only ${isEditMode ? '' : 'hidden'} whitespace-nowrap">
        <div class="flex items-center justify-center space-x-1.5">
          <button onclick="openEditProjectModal('${p.id}')" class="p-1.5 rounded-lg bg-blue-50 text-blue-600 hover:bg-blue-100 transition-colors" title="Edit Project">
            <i data-lucide="edit-2" class="w-3.5 h-3.5"></i>
          </button>
          <button onclick="deleteProject('${p.id}')" class="p-1.5 rounded-lg bg-rose-50 text-rose-600 hover:bg-rose-100 transition-colors" title="Hapus Project">
            <i data-lucide="trash-2" class="w-3.5 h-3.5"></i>
          </button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });

  // Update Footer Totals
  const elFootNilai = document.getElementById('tfootTotalNilai');
  if (elFootNilai) elFootNilai.innerText = formatRupiah(sumNilai);
  const elFootOmset = document.getElementById('tfootTotalOmset');
  if (elFootOmset) elFootOmset.innerText = formatRupiah(sumOmset);
  const elFootRatio = document.getElementById('tfootRatio');
  if (elFootRatio) {
    const avgRatio = sumNilai > 0 ? ((sumOmset / sumNilai) * 100).toFixed(1) + '%' : '-';
    elFootRatio.innerText = avgRatio;
  }

  if (window.lucide) lucide.createIcons();
}

function renderContinuePartnersSection(partners) {
  // Obsolete: Tabel dan showcase kontrak continue disederhanakan ke format Divisi CCTV
}

function renderProjectCharts() {
  if (!appData) return;
  const pDiv = appData.cctv_division || appData.project_division || {};
  const projects = pDiv.projects || [];
  const kpi = pDiv.kpi || {};

  // 1. Chart Bar: Nilai Project vs Omset Jasa (HANYA 2 PILIHAN & PER BULAN)
  const ctxCat = document.getElementById('chartProjectCategories');
  if (ctxCat) {
    if (chartProjectCategoriesInstance) chartProjectCategoriesInstance.destroy();

    // Dapatkan daftar bulan yang memiliki transaksi
    const distinctMonths = [];
    INDO_MONTHS.forEach(m => {
      if (projects.some(p => (p.bulan || getIndonesianMonth(p.tanggal)) === m)) {
        distinctMonths.push(m);
      }
    });

    // Inisialisasi struktur breakdown
    const breakdown = {};
    distinctMonths.forEach(m => {
      breakdown[m] = {
        'PC & LAPTOP': { count: 0, val: 0, omset: 0 },
        'CCTV & JARINGAN': { count: 0, val: 0, omset: 0 }
      };
    });

    const totCat = {
      'PC & LAPTOP': { count: 0, val: 0, omset: 0 },
      'CCTV & JARINGAN': { count: 0, val: 0, omset: 0 }
    };

    projects.forEach(p => {
      const m = p.bulan || getIndonesianMonth(p.tanggal) || 'Lainnya';
      const cat = normalizeProjectCategory(p.nama_project || p.client_name);
      const v = p.total_nilai_project ?? p.contract_value ?? 0;
      const o = p.omset_jasa ?? p.tech_omset ?? 0;

      if (!breakdown[m]) {
        breakdown[m] = {
          'PC & LAPTOP': { count: 0, val: 0, omset: 0 },
          'CCTV & JARINGAN': { count: 0, val: 0, omset: 0 }
        };
        if (!distinctMonths.includes(m)) distinctMonths.push(m);
      }
      if (breakdown[m][cat]) {
        breakdown[m][cat].count += 1;
        breakdown[m][cat].val += v;
        breakdown[m][cat].omset += o;
      }
      if (totCat[cat]) {
        totCat[cat].count += 1;
        totCat[cat].val += v;
        totCat[cat].omset += o;
      }
    });

    // Tentukan data berdasarkan selectedChartComparisonMonth
    let labels = [];
    let valuesData = [];
    let omsetsData = [];

    if (selectedChartComparisonMonth === 'total_accumulated') {
      labels = ['PC & LAPTOP (Total)', 'CCTV & JARINGAN (Total)'];
      valuesData = [totCat['PC & LAPTOP'].val, totCat['CCTV & JARINGAN'].val];
      omsetsData = [totCat['PC & LAPTOP'].omset, totCat['CCTV & JARINGAN'].omset];
    } else if (selectedChartComparisonMonth && selectedChartComparisonMonth !== 'all_months' && breakdown[selectedChartComparisonMonth]) {
      const mData = breakdown[selectedChartComparisonMonth];
      labels = [`PC & LAPTOP (${selectedChartComparisonMonth})`, `CCTV & JARINGAN (${selectedChartComparisonMonth})`];
      valuesData = [mData['PC & LAPTOP'].val, mData['CCTV & JARINGAN'].val];
      omsetsData = [mData['PC & LAPTOP'].omset, mData['CCTV & JARINGAN'].omset];
    } else {
      // Default: Tampilkan perbandingan untuk 2 pilihan per bulan
      distinctMonths.forEach(m => {
        labels.push(`${m}: PC & LAPTOP`);
        valuesData.push(breakdown[m]['PC & LAPTOP'].val);
        omsetsData.push(breakdown[m]['PC & LAPTOP'].omset);

        labels.push(`${m}: CCTV & JARINGAN`);
        valuesData.push(breakdown[m]['CCTV & JARINGAN'].val);
        omsetsData.push(breakdown[m]['CCTV & JARINGAN'].omset);
      });
      if (labels.length === 0) {
        labels = ['Belum ada data project CCTV'];
        valuesData = [0];
        omsetsData = [0];
      }
    }

    chartProjectCategoriesInstance = new Chart(ctxCat, {
      type: 'bar',
      data: {
        labels: labels,
        datasets: [
          {
            label: 'Total Nilai Project',
            data: valuesData,
            backgroundColor: '#059669',
            borderRadius: 8,
            borderSkipped: false
          },
          {
            label: 'Omset Jasa Didapatkan',
            data: omsetsData,
            backgroundColor: '#d97706',
            borderRadius: 8,
            borderSkipped: false
          }
        ]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
          legend: { display: false },
          tooltip: {
            callbacks: {
              label: (ctx) => `${ctx.dataset.label}: ${formatRupiah(ctx.raw)}`,
              afterBody: (items) => {
                if (items.length >= 2) {
                  const valPrj = items[0].raw || 0;
                  const valOms = items[1].raw || 0;
                  const ratio = valPrj > 0 ? ((valOms / valPrj) * 100).toFixed(1) : '0';
                  return [`Rasio Omset Jasa: ${ratio}%`];
                }
                return [];
              }
            }
          }
        },
        scales: {
          y: {
            beginAtZero: true,
            ticks: {
              callback: (v) => formatRupiahShort(v)
            },
            grid: { color: 'rgba(226, 232, 240, 0.6)' }
          },
          x: {
            grid: { display: false },
            ticks: {
              maxRotation: 35,
              minRotation: 0,
              font: { size: 11, weight: '600' }
            }
          }
        }
      }
    });

    // Render Matriks Tabel Perbandingan di bawah Chart
    const tbodyComp = document.getElementById('tbodyComparisonMonthly');
    if (tbodyComp) {
      let rowsHtml = '';
      let grandCnt = 0;
      let grandVal = 0;
      let grandOmset = 0;

      distinctMonths.forEach(m => {
        ['PC & LAPTOP', 'CCTV & JARINGAN'].forEach(cat => {
          const item = breakdown[m][cat];
          if (item && (item.count > 0 || item.val > 0)) {
            const ratio = item.val > 0 ? ((item.omset / item.val) * 100).toFixed(1) + '%' : '0%';
            grandCnt += item.count;
            grandVal += item.val;
            grandOmset += item.omset;
            const catBadgeClass = cat === 'PC & LAPTOP'
              ? 'bg-blue-50 text-blue-700 border-blue-200'
              : 'bg-emerald-50 text-emerald-700 border-emerald-200';

            rowsHtml += `
              <tr class="hover:bg-slate-50 transition-colors">
                <td class="py-2.5 px-3 font-bold text-slate-800">${m}</td>
                <td class="py-2.5 px-3">
                  <span class="px-2 py-0.5 rounded text-[10px] font-bold border ${catBadgeClass}">${cat}</span>
                </td>
                <td class="py-2.5 px-3 text-center text-slate-600 font-semibold">${item.count}</td>
                <td class="py-2.5 px-3 text-right font-bold text-emerald-700">${formatRupiah(item.val)}</td>
                <td class="py-2.5 px-3 text-right font-bold text-amber-700">${formatRupiah(item.omset)}</td>
                <td class="py-2.5 px-3 text-center">
                  <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-amber-50 text-amber-700 border border-amber-200/80">${ratio}</span>
                </td>
              </tr>
            `;
          }
        });
      });

      // Subtotal per Kategori (2 Pilihan)
      ['PC & LAPTOP', 'CCTV & JARINGAN'].forEach(cat => {
        const tc = totCat[cat] || { count: 0, val: 0, omset: 0 };
        const tRatio = tc.val > 0 ? ((tc.omset / tc.val) * 100).toFixed(1) + '%' : '0%';
        rowsHtml += `
          <tr class="bg-slate-50/80 font-semibold border-t border-slate-200 text-slate-700">
            <td class="py-2 px-3 text-slate-400 italic text-[11px]">Subtotal</td>
            <td class="py-2 px-3 font-bold text-slate-800">${cat} (Semua Bulan)</td>
            <td class="py-2 px-3 text-center font-bold">${tc.count}</td>
            <td class="py-2 px-3 text-right font-bold text-emerald-700">${formatRupiah(tc.val)}</td>
            <td class="py-2 px-3 text-right font-bold text-amber-700">${formatRupiah(tc.omset)}</td>
            <td class="py-2 px-3 text-center">
              <span class="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 text-slate-700 border border-slate-200">${tRatio}</span>
            </td>
          </tr>
        `;
      });

      // Total Keseluruhan
      const grandRatio = grandVal > 0 ? ((grandOmset / grandVal) * 100).toFixed(1) + '%' : '0%';
      rowsHtml += `
        <tr class="bg-slate-100 font-bold border-t-2 border-slate-300 text-slate-900">
          <td class="py-2.5 px-3 uppercase text-[11px] tracking-wider" colspan="2">TOTAL KESELURUHAN</td>
          <td class="py-2.5 px-3 text-center">${grandCnt}</td>
          <td class="py-2.5 px-3 text-right text-emerald-800 text-xs">${formatRupiah(grandVal)}</td>
          <td class="py-2.5 px-3 text-right text-amber-800 text-xs">${formatRupiah(grandOmset)}</td>
          <td class="py-2.5 px-3 text-center">
            <span class="px-2.5 py-0.5 rounded-full text-[10px] font-black bg-emerald-100 text-emerald-800 border border-emerald-300">${grandRatio}</span>
          </td>
        </tr>
      `;

      tbodyComp.innerHTML = rowsHtml;
    }
  }

  // 2. Chart Donut: Proporsi Omset Jasa vs Sisa Nilai Project
  const ctxDist = document.getElementById('chartProjectDistribution');
  if (ctxDist) {
    const totVal = kpi.total_nilai_project ?? kpi.total_contract_value ?? 0;
    const totOmset = kpi.total_omset_jasa ?? kpi.total_tech_omset ?? 0;
    const procurementVal = Math.max(0, totVal - totOmset);

    if (chartProjectDistributionInstance) chartProjectDistributionInstance.destroy();
    chartProjectDistributionInstance = new Chart(ctxDist, {
      type: 'doughnut',
      data: {
        labels: ['Omset Jasa Didapatkan', 'Pengadaan Unit & Hardware'],
        datasets: [{
          data: totVal > 0 ? [totOmset, procurementVal] : [1, 1],
          backgroundColor: ['#d97706', '#059669'],
          borderWidth: 2,
          borderColor: '#ffffff'
        }]
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '68%',
        plugins: {
          legend: {
            position: 'bottom',
            labels: { boxWidth: 12, font: { size: 10 } }
          },
          tooltip: {
            callbacks: {
              label: (ctx) => {
                if (totVal <= 0) return `${ctx.label}: Rp 0`;
                return `${ctx.label}: ${formatRupiah(ctx.raw)} (${((ctx.raw / totVal) * 100).toFixed(1)}%)`;
              }
            }
          }
        }
      }
    });
  }
}

function filterProjectCategory(category) {
  currentProjectCategory = category;
  ['All', 'CCTV', 'Jaringan', 'Maintenance', 'Continue'].forEach(c => {
    const key = c === 'All' ? 'All' : (c === 'CCTV' ? 'Cctv' : (c === 'Jaringan' ? 'Net' : (c === 'Maintenance' ? 'Maint' : 'Cont')));
    const btn = document.getElementById(`btnPrj${key}`);
    if (btn) {
      if (c === category) {
        btn.className = 'px-2.5 py-1 rounded-lg bg-white shadow-xs text-slate-900 font-bold';
      } else {
        btn.className = 'px-2.5 py-1 rounded-lg text-slate-600 hover:text-slate-900 font-semibold';
      }
    }
  });
  renderProjectsView();
  if (window.lucide) lucide.createIcons();
}

function onSearchProjectInput(val) {
  projectSearchQuery = (val || '').trim();
  renderProjectsView();
}

// ================= EDIT MODE LOGIC =================
function toggleEditMode() {
  isEditMode = !isEditMode;
  const label = document.getElementById('labelEditMode');
  const banner = document.getElementById('editModeBanner');
  const btnToggle = document.getElementById('btnToggleEdit');

  if (isEditMode) {
    if (label) label.innerText = 'Mode Edit: ON';
    if (banner) banner.classList.remove('hidden');
    if (btnToggle) {
      btnToggle.className = 'flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border border-amber-400 text-xs font-bold bg-amber-50 text-amber-800 transition-all shadow-sm ring-2 ring-amber-300';
    }
    document.body.classList.add('edit-mode-active');
    document.querySelectorAll('.btn-edit-only').forEach(el => el.classList.remove('hidden'));
    showToast('Mode Edit diaktifkan. Menu import/export, sinkronisasi, dan edit data ditampilkan.', 'info');
  } else {
    if (label) label.innerText = 'Mode Edit: OFF';
    if (banner) banner.classList.add('hidden');
    if (btnToggle) {
      btnToggle.className = 'flex items-center space-x-1.5 px-3 py-1.5 rounded-xl border border-slate-200 text-xs font-semibold bg-white text-slate-700 hover:bg-slate-50 transition-all shadow-sm';
    }
    document.body.classList.remove('edit-mode-active');
    document.querySelectorAll('.btn-edit-only').forEach(el => el.classList.add('hidden'));
    showToast('Mode Presentasi Aktif (Mode Edit Nonaktif). Menu backend & import-export disembunyikan.', 'info');
  }

  if (window.lucide) lucide.createIcons();
}

async function saveAllChangesToServer() {
  try {
    const res = await fetch('/api/data', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(appData)
    });
    const json = await res.json();
    if (json.status === 'success') {
      appData = json.data;
      renderAllViews();
      showToast('Perubahan berhasil disimpan permanen ke server!');
    } else {
      showToast('Gagal menyimpan: ' + json.message, 'error');
    }
  } catch (err) {
    console.error('Save error:', err);
    showToast('Gagal terhubung ke server', 'error');
  }
}

// Modal Edit Monthly Data
function onEditModalYearChange(year) {
  const modalYear = document.getElementById('modalEditYear');
  if (modalYear) modalYear.innerText = year;
  populateMonthSelect(year);
  loadMonthEditFields();
}
window.onEditModalYearChange = onEditModalYearChange;

function populateMonthSelect(year, selectedIndex = 0) {
  const select = document.getElementById('editMonthSelect');
  if (!select) return;
  const months = (appData.monthly_data && appData.monthly_data[String(year)]) || [];

  select.innerHTML = '';
  months.forEach((m, idx) => {
    const opt = document.createElement('option');
    opt.value = idx;
    opt.innerText = m.month;
    if (idx === selectedIndex) opt.selected = true;
    select.appendChild(opt);
  });
}

function openEditMonthlyModal(monthIndex = 0) {
  const modal = document.getElementById('modalEditMonthly');
  const yearSelect = document.getElementById('editModalYearSelect');
  const modalYear = document.getElementById('modalEditYear');
  if (!modal) return;

  const editYear = currentYear;
  if (yearSelect) yearSelect.value = String(editYear);
  if (modalYear) modalYear.innerText = editYear;

  populateMonthSelect(editYear, monthIndex);
  loadMonthEditFields();
  modal.classList.remove('hidden');
  if (window.lucide) lucide.createIcons();
}

function loadMonthEditFields() {
  const yearSelect = document.getElementById('editModalYearSelect');
  const editYear = yearSelect ? yearSelect.value : String(currentYear);
  const select = document.getElementById('editMonthSelect');
  if (!select) return;
  const idx = parseInt(select.value) || 0;
  const months = (appData.monthly_data && appData.monthly_data[String(editYear)]) || [];
  const m = months[idx] || {};

  document.getElementById('editNotaMasuk').value = m.nota_masuk || 0;
  document.getElementById('editNotaKeluar').value = m.nota_keluar || 0;
  document.getElementById('editNotaCancel').value = m.nota_cancel || 0;
  document.getElementById('editOmset').value = m.omset || 0;
}

function applyMonthEdit() {
  const yearSelect = document.getElementById('editModalYearSelect');
  const editYear = yearSelect ? yearSelect.value : String(currentYear);
  const select = document.getElementById('editMonthSelect');
  if (!select) return;
  const idx = parseInt(select.value);
  const months = (appData.monthly_data && appData.monthly_data[String(editYear)]) || [];

  if (months[idx]) {
    months[idx].nota_masuk = parseInt(document.getElementById('editNotaMasuk').value) || 0;
    months[idx].nota_keluar = parseInt(document.getElementById('editNotaKeluar').value) || 0;
    months[idx].nota_cancel = parseInt(document.getElementById('editNotaCancel').value) || 0;
    months[idx].omset = parseInt(document.getElementById('editOmset').value) || 0;

    saveAllChangesToServer();
    closeModal('modalEditMonthly');
  }
}

// Modal Project CCTV (Format Baru: nama_project, total_nilai_project, omset_jasa)
function openAddProjectModal() {
  document.getElementById('modalProjectTitle').innerText = 'Tambah Project CCTV (2 Pilihan)';
  document.getElementById('prjEditId').value = '';
  
  const today = new Date().toISOString().split('T')[0];
  const dateInput = document.getElementById('prjInputDate');
  if (dateInput) {
    dateInput.value = today;
    onProjectDateChange(today);
  }
  
  const nameSelect = document.getElementById('prjInputName');
  if (nameSelect) nameSelect.value = 'PC & LAPTOP';
  
  document.getElementById('prjInputValue').value = '';
  document.getElementById('prjInputTechOmset').value = '';
  
  const valPrev = document.getElementById('prjValuePreview');
  if (valPrev) valPrev.innerText = '';
  const omsetPrev = document.getElementById('prjOmsetPreview');
  if (omsetPrev) omsetPrev.innerText = '';

  document.getElementById('modalEditProject').classList.remove('hidden');
  if (window.lucide) lucide.createIcons();
}

function onProjectValueChange(val) {
  const num = parseInt(val) || 0;
  const pPreview = document.getElementById('prjValuePreview');
  if (pPreview) pPreview.innerText = num > 0 ? formatRupiah(num) : '';
  
  // Jika omset jasa kosong atau 0, tawarkan default estimasi (~38%)
  const omsetInput = document.getElementById('prjInputTechOmset');
  if (omsetInput && (!omsetInput.value || parseInt(omsetInput.value) === 0)) {
    const est = Math.round(num * 0.38);
    omsetInput.value = est > 0 ? est : '';
    onProjectOmsetChange(omsetInput.value);
  }
}

function onProjectOmsetChange(val) {
  const num = parseInt(val) || 0;
  const pPreview = document.getElementById('prjOmsetPreview');
  if (pPreview) {
    const totalVal = parseInt(document.getElementById('prjInputValue').value) || 0;
    const ratio = totalVal > 0 ? ` (${((num / totalVal) * 100).toFixed(1)}% dari nilai project)` : '';
    pPreview.innerText = num > 0 ? `${formatRupiah(num)}${ratio}` : '';
  }
}

function openEditProjectModal(id) {
  const pDiv = appData.cctv_division || appData.project_division || {};
  const prj = (pDiv.projects || []).find(p => p.id === id);
  if (!prj) return;

  const prjCat = normalizeProjectCategory(prj.nama_project || prj.client_name || '');
  const totalVal = prj.total_nilai_project ?? prj.contract_value ?? 0;
  const omsetJasa = prj.omset_jasa ?? prj.tech_omset ?? 0;
  const prjDate = prj.tanggal || new Date().toISOString().split('T')[0];

  document.getElementById('modalProjectTitle').innerText = `Edit: ${prjCat}`;
  document.getElementById('prjEditId').value = prj.id;
  
  const dateInput = document.getElementById('prjInputDate');
  if (dateInput) {
    dateInput.value = prjDate;
    onProjectDateChange(prjDate);
  }

  const nameSelect = document.getElementById('prjInputName');
  if (nameSelect) nameSelect.value = prjCat;
  
  document.getElementById('prjInputValue').value = totalVal || '';
  document.getElementById('prjInputTechOmset').value = omsetJasa || '';

  onProjectValueChange(totalVal);
  onProjectOmsetChange(omsetJasa);

  document.getElementById('modalEditProject').classList.remove('hidden');
  if (window.lucide) lucide.createIcons();
}

function saveProject() {
  const editId = document.getElementById('prjEditId').value;
  const dateInput = document.getElementById('prjInputDate');
  const dateVal = (dateInput && dateInput.value) ? dateInput.value : new Date().toISOString().split('T')[0];
  const monthName = getIndonesianMonth(dateVal) || 'Lainnya';

  const nameSelect = document.getElementById('prjInputName');
  const name = nameSelect ? normalizeProjectCategory(nameSelect.value) : 'PC & LAPTOP';

  const totalVal = parseInt(document.getElementById('prjInputValue').value) || 0;
  if (totalVal <= 0) {
    showToast('Total nilai project harus lebih besar dari 0!', 'error');
    return;
  }

  let omsetJasa = parseInt(document.getElementById('prjInputTechOmset').value);
  if (isNaN(omsetJasa) || omsetJasa < 0) {
    omsetJasa = Math.round(totalVal * 0.38);
  }

  if (!appData.cctv_division) appData.cctv_division = { projects: [] };
  if (!appData.cctv_division.projects) appData.cctv_division.projects = [];

  const prjCount = appData.cctv_division.projects.length;
  const payload = {
    id: editId || ('CCTV-' + String(prjCount + 1).padStart(2, '0')),
    tanggal: dateVal,
    bulan: monthName,
    nama_project: name,
    total_nilai_project: totalVal,
    omset_jasa: omsetJasa
  };

  if (editId) {
    const idx = appData.cctv_division.projects.findIndex(p => p.id === editId);
    if (idx !== -1) {
      appData.cctv_division.projects[idx] = payload;
    } else {
      appData.cctv_division.projects.push(payload);
    }
  } else {
    appData.cctv_division.projects.push(payload);
  }

  // Jaga sinkronisasi dengan alias project_division
  appData.project_division = appData.cctv_division;

  saveAllChangesToServer();
  closeModal('modalEditProject');
  showToast('Project CCTV berhasil disimpan!');
}

function deleteProject(id) {
  if (!confirm('Yakin ingin menghapus data project CCTV ini?')) return;
  const pDiv = appData.cctv_division || appData.project_division;
  if (pDiv && pDiv.projects) {
    pDiv.projects = pDiv.projects.filter(p => p.id !== id);
    appData.cctv_division = pDiv;
    appData.project_division = pDiv;
    saveAllChangesToServer();
    showToast('Project CCTV berhasil dihapus.');
  }
}

// Modal Reset Data
async function confirmResetData() {
  if (!confirm('PERHATIAN: Apakah Anda yakin ingin mereset seluruh data kembali ke benchmark default STARCOMP RAJAWALI?')) return;

  try {
    const res = await fetch('/api/reset', { method: 'POST' });
    const json = await res.json();
    if (json.status === 'success') {
      appData = json.data;
      renderAllViews();
      showToast('Data berhasil direset ke benchmark awal!');
    } else {
      showToast('Gagal mereset: ' + json.message, 'error');
    }
  } catch (err) {
    console.error('Reset error:', err);
    showToast('Terjadi kesalahan saat mereset data', 'error');
  }
}

function closeModal(modalId) {
  const m = document.getElementById(modalId);
  if (m) m.classList.add('hidden');
}

// ================= EXCEL IMPORT MODAL =================
function openImportModal() {
  const modal = document.getElementById('modalImportExcel');
  if (modal) modal.classList.remove('hidden');
  const btn = document.getElementById('btnSubmitImport');
  if (btn) {
    btn.disabled = true;
    btn.classList.add('opacity-50', 'cursor-not-allowed');
  }
  const fileInput = document.getElementById('excelFileInput');
  if (fileInput) fileInput.value = '';
  const label = document.getElementById('selectedFileName');
  if (label) label.innerText = 'Maksimal ukuran file 16MB (.xlsx)';
  if (window.lucide) lucide.createIcons();
}

function handleFileSelected(input) {
  const btn = document.getElementById('btnSubmitImport');
  const label = document.getElementById('selectedFileName');
  if (input.files && input.files[0]) {
    const file = input.files[0];
    if (label) label.innerHTML = `<strong>Berkas terpilih:</strong> ${file.name} (${(file.size / 1024).toFixed(1)} KB)`;
    if (btn) {
      btn.disabled = false;
      btn.classList.remove('opacity-50', 'cursor-not-allowed');
    }
  }
}

async function submitExcelImport() {
  const input = document.getElementById('excelFileInput');
  if (!input.files || !input.files[0]) return;

  const formData = new FormData();
  formData.append('file', input.files[0]);

  const btn = document.getElementById('btnSubmitImport');
  if (btn) {
    btn.innerText = 'Mengunggah & Memproses...';
    btn.disabled = true;
  }

  try {
    const res = await fetch('/api/import-excel', {
      method: 'POST',
      body: formData
    });
    const json = await res.json();
    if (json.status === 'success') {
      appData = json.data;
      renderAllViews();
      closeModal('modalImportExcel');
      showToast(json.message);
    } else {
      showToast('Gagal import: ' + json.message, 'error');
    }
  } catch (err) {
    console.error('Import error:', err);
    showToast('Terjadi kesalahan saat memproses import Excel', 'error');
  } finally {
    if (btn) {
      btn.innerHTML = '<i data-lucide="check" class="w-4 h-4"></i><span>Proses Import</span>';
      btn.disabled = false;
      if (window.lucide) lucide.createIcons();
    }
  }
}

// ================= FULLSCREEN WEB PRESENTATION MODE =================
function enterPresentationMode(targetTab = null) {
  isPresentationMode = true;
  document.body.classList.add('presentation-mode-active');

  const presBar = document.getElementById('presentationBar');
  if (presBar) {
    presBar.classList.remove('hidden');
    presBar.style.display = 'flex';
  }

  // Request native browser fullscreen
  const elem = document.documentElement;
  try {
    if (elem.requestFullscreen) {
      elem.requestFullscreen().catch(err => console.log('Fullscreen request bypassed:', err));
    } else if (elem.webkitRequestFullscreen) {
      elem.webkitRequestFullscreen();
    } else if (elem.msRequestFullscreen) {
      elem.msRequestFullscreen();
    }
  } catch (err) {
    console.log('Fullscreen API error:', err);
  }

  // If specific tab specified, switch to it, otherwise keep current tab
  if (targetTab) {
    switchTab(targetTab);
  } else {
    switchTab(currentActiveTab || 'tab-kpi');
  }

  // Sync year selector in presentation bar
  const presYearSelect = document.getElementById('presSelectYear');
  if (presYearSelect) presYearSelect.value = String(currentYear);

  // Resize charts to fit wider fullscreen canvas
  setTimeout(() => {
    window.dispatchEvent(new Event('resize'));
    resizeAllActiveCharts();
  }, 100);

  showToast('Mode Presentasi Layar Penuh Aktif. Navigasi: [⬅️ / ➡️] Ganti Tab, [ESC] Keluar.', 'info');
  if (window.lucide) lucide.createIcons();
}

function exitPresentationMode() {
  if (!isPresentationMode && !document.body.classList.contains('presentation-mode-active')) return;

  isPresentationMode = false;
  document.body.classList.remove('presentation-mode-active');

  const presBar = document.getElementById('presentationBar');
  if (presBar) {
    presBar.classList.add('hidden');
    presBar.style.display = 'none';
  }

  // Exit browser fullscreen if active
  try {
    if (document.fullscreenElement || document.webkitFullscreenElement || document.msFullscreenElement) {
      if (document.exitFullscreen) {
        document.exitFullscreen().catch(err => console.log('Exit fullscreen bypassed:', err));
      } else if (document.webkitExitFullscreen) {
        document.webkitExitFullscreen();
      } else if (document.msExitFullscreen) {
        document.msExitFullscreen();
      }
    }
  } catch (err) {
    console.log('Exit fullscreen error:', err);
  }

  // Resize charts back to normal layout
  setTimeout(() => {
    window.dispatchEvent(new Event('resize'));
    resizeAllActiveCharts();
  }, 100);

  showToast('Keluar dari Mode Presentasi.', 'info');
}

function togglePresentationMode(targetTab = null) {
  if (isPresentationMode || document.body.classList.contains('presentation-mode-active')) {
    exitPresentationMode();
  } else {
    enterPresentationMode(targetTab);
  }
}

// Helpers for cycling tabs in presentation mode
function cycleNextTab() {
  const tabs = ['tab-kpi', 'tab-omset', 'tab-project'];
  const currentIndex = tabs.indexOf(currentActiveTab);
  const nextIndex = (currentIndex + 1) % tabs.length;
  switchTab(tabs[nextIndex]);
}

function cyclePrevTab() {
  const tabs = ['tab-kpi', 'tab-omset', 'tab-project'];
  const currentIndex = tabs.indexOf(currentActiveTab);
  const prevIndex = (currentIndex - 1 + tabs.length) % tabs.length;
  switchTab(tabs[prevIndex]);
}

function resizeAllActiveCharts() {
  const instances = [
    chartTicketRatioInstance,
    chartMonthlyTicketsInstance,
    chartMonthlyRevenueLineInstance,
    chartRevenueMultiYearInstance,
    chartTicketsMultiYearInstance,
    chartProjectCategoriesInstance,
    chartProjectDistributionInstance
  ];
  instances.forEach(chart => {
    if (chart && typeof chart.resize === 'function') {
      try { chart.resize(); } catch (e) {}
    }
  });
}

// Sync with native browser fullscreen changes (e.g. user pressed browser ESC)
function onFullscreenChange() {
  const isFs = !!(document.fullscreenElement || document.webkitFullscreenElement || document.mozFullScreenElement || document.msFullscreenElement);
  if (!isFs && isPresentationMode) {
    exitPresentationMode();
  }
}
document.addEventListener('fullscreenchange', onFullscreenChange);
document.addEventListener('webkitfullscreenchange', onFullscreenChange);
document.addEventListener('mozfullscreenchange', onFullscreenChange);
document.addEventListener('MSFullscreenChange', onFullscreenChange);

function setupKeyboardNavigation() {
  document.addEventListener('keydown', (e) => {
    // If modal is open, let modal handle ESC
    const anyModalOpen = document.querySelector('.modal-container:not(.hidden), [id^="modal"]:not(.hidden)');
    if (anyModalOpen && e.key === 'Escape') {
      return;
    }

    if (isPresentationMode) {
      if (e.key === 'Escape') {
        e.preventDefault();
        exitPresentationMode();
      } else if (e.key === 'ArrowRight' || e.key === ' ' || e.key === 'PageDown') {
        e.preventDefault();
        cycleNextTab();
      } else if (e.key === 'ArrowLeft' || e.key === 'PageUp') {
        e.preventDefault();
        cyclePrevTab();
      } else if (e.key === '1') {
        switchTab('tab-kpi');
      } else if (e.key === '2') {
        switchTab('tab-omset');
      } else if (e.key === '3') {
        switchTab('tab-project');
      }
    } else {
      // Shortcut P or F to toggle presentation when not typing in form input
      if ((e.key === 'p' || e.key === 'P') && !['INPUT', 'TEXTAREA', 'SELECT'].includes(document.activeElement.tagName)) {
        e.preventDefault();
        enterPresentationMode();
      }
    }
  });
}

// Backward compatibility aliases
window.openPresentationMode = function(tabOrSlide) {
  if (typeof tabOrSlide === 'string') {
    enterPresentationMode(tabOrSlide);
  } else if (tabOrSlide === 4) {
    enterPresentationMode('tab-project');
  } else {
    enterPresentationMode();
  }
};
window.closePresentationMode = exitPresentationMode;
window.togglePresentationMode = togglePresentationMode;
window.enterPresentationMode = enterPresentationMode;
window.exitPresentationMode = exitPresentationMode;

// ================= REMOTE ACCESS, TAILSCALE & QR CODE =================
let networkInfoData = {
  currentMode: 'internet', // 'internet' | 'tailscale' | 'local'
  localUrl: window.location.origin,
  tailscaleUrl: '',
  internetUrl: '',
  tailscaleActive: false,
  funnelActive: false,
  hostname: ''
};

async function fetchNetworkInfo() {
  try {
    const res = await fetch('/api/network-info');
    const json = await res.json();
    if (json.status === 'success') {
      networkInfoData.localUrl = json.local_url || json.network_url || window.location.origin;
      networkInfoData.tailscaleUrl = json.tailscale_url || (json.tailscale && json.tailscale.tailscale_url) || '';
      networkInfoData.internetUrl = json.internet_url || (json.tailscale && json.tailscale.funnel_url) || '';
      networkInfoData.tailscaleActive = !!(json.tailscale && json.tailscale.active);
      networkInfoData.funnelActive = !!(json.tailscale && json.tailscale.funnel_active);
      networkInfoData.hostname = json.hostname || '';

      // Default mode: Prefer internet if available, else tailscale, else local
      if (networkInfoData.internetUrl) {
        networkInfoData.currentMode = 'internet';
      } else if (networkInfoData.tailscaleUrl) {
        networkInfoData.currentMode = 'tailscale';
      } else {
        networkInfoData.currentMode = 'local';
      }
      updateNetworkModeUI();
    }
  } catch (err) {
    console.error('Network info fetch error:', err);
  }
}

function getActiveNetworkUrl() {
  if (networkInfoData.currentMode === 'internet' && networkInfoData.internetUrl) {
    return networkInfoData.internetUrl;
  }
  if (networkInfoData.currentMode === 'tailscale' && networkInfoData.tailscaleUrl) {
    return networkInfoData.tailscaleUrl;
  }
  return networkInfoData.localUrl || window.location.origin;
}

function switchNetworkMode(mode) {
  if (['internet', 'tailscale', 'local'].includes(mode)) {
    networkInfoData.currentMode = mode;
    updateNetworkModeUI();
    renderQrCodes();
  }
}
window.switchNetworkMode = switchNetworkMode;

function updateNetworkModeUI() {
  const mode = networkInfoData.currentMode;
  const tabInternet = document.getElementById('netTabInternet');
  const tabTailscale = document.getElementById('netTabTailscale');
  const tabLocal = document.getElementById('netTabLocal');
  const bannerDesc = document.getElementById('netBannerDesc');
  const bannerIcon = document.getElementById('netBannerIcon');
  const bannerText = document.getElementById('netBannerText');
  const badgeMode = document.getElementById('netBadgeMode');
  const tipBox = document.getElementById('netTipBox');
  const tipText = document.getElementById('netTipText');
  const inputUrl = document.getElementById('inputLocalNetworkUrl');
  const btnOpen = document.getElementById('btnOpenNetworkUrl');

  const activeUrl = getActiveNetworkUrl();
  if (inputUrl) inputUrl.value = activeUrl;
  if (btnOpen) btnOpen.href = activeUrl;

  const activeTabClasses = ['bg-white', 'text-blue-700', 'shadow-sm', 'font-bold'];
  const inactiveTabClasses = ['text-slate-600', 'hover:text-slate-900', 'hover:bg-white/60'];

  [tabInternet, tabTailscale, tabLocal].forEach(tab => {
    if (!tab) return;
    activeTabClasses.forEach(c => tab.classList.remove(c));
    inactiveTabClasses.forEach(c => tab.classList.add(c));
  });

  if (mode === 'internet') {
    if (tabInternet) {
      inactiveTabClasses.forEach(c => tabInternet.classList.remove(c));
      activeTabClasses.forEach(c => tabInternet.classList.add(c));
    }
    if (badgeMode) {
      badgeMode.textContent = 'HTTPS INTERNET';
      badgeMode.className = 'text-[10px] font-semibold text-emerald-700 bg-emerald-100 px-1.5 py-0.5 rounded';
    }
    if (bannerDesc) {
      bannerDesc.className = 'p-3 bg-blue-50/70 rounded-xl border border-blue-100 text-left flex items-start space-x-2 text-xs text-blue-950';
    }
    if (bannerIcon) bannerIcon.setAttribute('data-lucide', 'globe');
    if (bannerText) {
      bannerText.innerHTML = '<strong>Akses Internet Publik:</strong> Dapat dibuka dari mana saja lewat browser HP / Laptop tanpa perlu VPN atau aplikasi tambahan.';
    }
    if (tipBox) {
      tipBox.className = 'p-2.5 bg-emerald-50 rounded-xl border border-emerald-100 text-left flex items-start space-x-2 text-xs text-emerald-900';
    }
    if (tipText) {
      tipText.innerHTML = '<strong>Status:</strong> Terkoneksi online via Tailscale Funnel dengan enkripsi TLS resmi (Let\'s Encrypt).';
    }
  } else if (mode === 'tailscale') {
    if (tabTailscale) {
      inactiveTabClasses.forEach(c => tabTailscale.classList.remove(c));
      activeTabClasses.forEach(c => tabTailscale.classList.add(c));
    }
    if (badgeMode) {
      badgeMode.textContent = 'TAILSCALE MESH';
      badgeMode.className = 'text-[10px] font-semibold text-indigo-700 bg-indigo-100 px-1.5 py-0.5 rounded';
    }
    if (bannerDesc) {
      bannerDesc.className = 'p-3 bg-indigo-50/70 rounded-xl border border-indigo-100 text-left flex items-start space-x-2 text-xs text-indigo-950';
    }
    if (bannerIcon) bannerIcon.setAttribute('data-lucide', 'shield-check');
    if (bannerText) {
      bannerText.innerHTML = '<strong>Akses Tailscale Private:</strong> Jaringan mesh privat peer-to-peer terenkripsi WireGuard khusus untuk perangkat yang terhubung Tailscale.';
    }
    if (tipBox) {
      tipBox.className = 'p-2.5 bg-indigo-50 rounded-xl border border-indigo-100 text-left flex items-start space-x-2 text-xs text-indigo-900';
    }
    if (tipText) {
      tipText.innerHTML = '<strong>Tips:</strong> Pastikan perangkat HP / Tablet telah login ke akun Tailnet Anda untuk mengakses tautan ini.';
    }
  } else {
    // local WiFi
    if (tabLocal) {
      inactiveTabClasses.forEach(c => tabLocal.classList.remove(c));
      activeTabClasses.forEach(c => tabLocal.classList.add(c));
    }
    if (badgeMode) {
      badgeMode.textContent = 'WIFI LAN';
      badgeMode.className = 'text-[10px] font-semibold text-sky-700 bg-sky-100 px-1.5 py-0.5 rounded';
    }
    if (bannerDesc) {
      bannerDesc.className = 'p-3 bg-slate-100 rounded-xl border border-slate-200 text-left flex items-start space-x-2 text-xs text-slate-800';
    }
    if (bannerIcon) bannerIcon.setAttribute('data-lucide', 'wifi');
    if (bannerText) {
      bannerText.innerHTML = '<strong>Akses WiFi Lokal:</strong> Akses berkecepatan tinggi tanpa kuota internet saat berada di kantor / jaringan WiFi yang sama.';
    }
    if (tipBox) {
      tipBox.className = 'p-2.5 bg-amber-50 rounded-xl border border-amber-100 text-left flex items-start space-x-2 text-xs text-amber-900';
    }
    if (tipText) {
      tipText.innerHTML = '<strong>Tips:</strong> Pastikan HP / Tablet terhubung ke sinyal WiFi yang sama dengan komputer ini.';
    }
  }

  if (window.lucide) lucide.createIcons();
}

function renderQrCodes() {
  const modalContainer = document.getElementById('modalQrCanvas');
  if (modalContainer && window.QRCode) {
    modalContainer.innerHTML = '';
    const activeUrl = getActiveNetworkUrl();
    new QRCode(modalContainer, {
      text: activeUrl,
      width: 170,
      height: 170,
      colorDark: "#0f172a",
      colorLight: "#ffffff",
      correctLevel: QRCode.CorrectLevel.M
    });
  }
}

function openQrModal() {
  const modal = document.getElementById('modalQrCode');
  if (modal) {
    modal.classList.remove('hidden');
    updateNetworkModeUI();
    renderQrCodes();
  }
  if (window.lucide) lucide.createIcons();
}
window.openQrModal = openQrModal;

function copyNetworkUrl() {
  const input = document.getElementById('inputLocalNetworkUrl');
  if (input && input.value) {
    input.select();
    navigator.clipboard.writeText(input.value).then(() => {
      showToast('Tautan ' + networkInfoData.currentMode.toUpperCase() + ' berhasil disalin!');
    }).catch(() => {
      document.execCommand('copy');
      showToast('Tautan berhasil disalin!');
    });
  }
}
window.copyNetworkUrl = copyNetworkUrl;

// ================= GOOGLE SHEETS LIVE SYNC =================
let autoSyncInterval = null;

function openGoogleSheetsModal() {
  const modal = document.getElementById('modalGoogleSheets');
  if (modal) modal.classList.remove('hidden');
  const input = document.getElementById('inputGoogleSheetsUrl');
  if (input && !input.value) {
    try {
      const savedUrl = localStorage.getItem('last_gsheets_url');
      if (savedUrl) input.value = savedUrl;
    } catch (e) {}
  }
  if (window.lucide) lucide.createIcons();
}

async function submitGoogleSheetsSync(isAuto = false) {
  const input = document.getElementById('inputGoogleSheetsUrl');
  let url = (input && input.value ? input.value : '').trim();
  if (!url) {
    try {
      url = (localStorage.getItem('last_gsheets_url') || '').trim();
      if (url && input) input.value = url;
    } catch (e) {}
  }

  if (!url) {
    if (!isAuto) showToast('Silakan masukkan tautan atau ID Google Sheets!', 'error');
    return;
  }

  const btn = document.getElementById('btnSyncGSheets');
  if (btn && !isAuto) {
    btn.disabled = true;
    btn.innerHTML = '<i data-lucide="refresh-cw" class="w-3.5 h-3.5 animate-spin"></i><span>Menyinkronkan...</span>';
    if (window.lucide) lucide.createIcons();
  }

  try {
    const res = await fetch('/api/sync-google-sheets', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ sheet_url: url })
    });

    let json = null;
    try {
      json = await res.json();
    } catch (parseErr) {
      throw new Error(`Respon server tidak valid (${res.status} ${res.statusText || 'Error'})`);
    }

    if (res.ok && json && json.status === 'success') {
      appData = json.data;
      try {
        renderAllViews();
      } catch (renderErr) {
        console.error('Render error after sync:', renderErr);
      }
      showToast(json.message || 'Sinkronisasi Google Sheets berhasil!');
      closeModal('modalGoogleSheets');
      try {
        localStorage.setItem('last_gsheets_url', url);
      } catch (e) {}
    } else {
      const errMsg = (json && json.message) ? json.message : `Gagal sinkronisasi (Status: ${res.status})`;
      showToast('Gagal sinkronisasi: ' + errMsg, 'error');
    }
  } catch (err) {
    console.error('Google Sheets sync error:', err);
    showToast('Terjadi kesalahan sinkronisasi: ' + (err.message || 'Koneksi terputus'), 'error');
  } finally {
    if (btn && !isAuto) {
      btn.disabled = false;
      btn.innerHTML = '<i data-lucide="refresh-cw" class="w-3.5 h-3.5"></i><span>Sinkronkan Sekarang</span>';
      if (window.lucide) lucide.createIcons();
    }
  }
}

function toggleAutoSyncGSheets(checkbox) {
  if (checkbox.checked) {
    const gsEl = document.getElementById('inputGoogleSheetsUrl');
    let url = (gsEl && gsEl.value ? gsEl.value : '').trim();
    if (!url) {
      try {
        url = (localStorage.getItem('last_gsheets_url') || '').trim();
        if (url && gsEl) gsEl.value = url;
      } catch (e) {}
    }
    if (!url) {
      showToast('Masukkan URL Google Sheets terlebih dahulu!', 'error');
      checkbox.checked = false;
      return;
    }
    try {
      localStorage.setItem('last_gsheets_url', url);
    } catch (e) {}
    showToast('Auto-sync aktif (setiap 30 detik)', 'info');
    autoSyncInterval = setInterval(() => {
      submitGoogleSheetsSync(true);
    }, 30000);
  } else {
    if (autoSyncInterval) {
      clearInterval(autoSyncInterval);
      autoSyncInterval = null;
    }
    showToast('Auto-sync dinonaktifkan', 'info');
  }
}

// Hook fetchNetworkInfo into DOMContentLoaded
document.addEventListener('DOMContentLoaded', () => {
  fetchNetworkInfo().then(() => {
    setTimeout(renderQrCodes, 600);
  });
});
