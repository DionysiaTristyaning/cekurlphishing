// Pemeriksa URL Phishing - logika halaman.
// Keamanan: semua teks dari pengguna/API dimasukkan lewat textContent (tidak ada innerHTML),
// URL tidak pernah dijadikan tautan, tidak disimpan (tanpa localStorage/cookie), dan
// dikirim lewat badan POST, bukan query string.
"use strict";

// Arti fitur sama persis dengan notebook Bab 3 Cell 17 (arti_fitur)
const ARTI_FITUR = {
  host_length: "Panjang nama host (tanpa www.)",
  num_subdomains: "Jumlah subdomain",
  num_labels: "Jumlah bagian host yang dipisah titik",
  longest_label_len: "Panjang bagian host terpanjang",
  host_digits: "Jumlah angka pada host",
  host_digit_ratio: "Porsi angka terhadap panjang host",
  host_hyphens: "Jumlah tanda hubung pada host",
  host_entropy: "Keacakan karakter host (makin tinggi makin acak)",
  tld_length: "Panjang akhiran domain (TLD)",
  tld_is_classic: "1 jika TLD com/org/net/edu/gov/mil/int",
  tld_is_cc: "1 jika TLD 2 huruf (kode negara)",
  is_ip: "1 jika host berupa alamat IP",
  has_punycode: "1 jika host memuat 'xn--' (nama internasional)",
  free_host: "1 jika host memakai layanan hosting gratis dari daftar",
  kw_in_host: "Jumlah kata mencurigakan pada host",
};

const PANJANG_MAKS = 2048;
const $ = (sel) => document.querySelector(sel);

// Membuat elemen: el("p", {class: "x"}, "teks", anak, ...). Teks selalu lewat text node.
function el(tag, atribut = {}, ...anak) {
  const e = document.createElement(tag);
  for (const [k, v] of Object.entries(atribut)) {
    if (k === "class") e.className = v;
    else if (k === "style") Object.assign(e.style, v);   // CSSOM, diizinkan CSP
    else e.setAttribute(k, v);
  }
  for (const a of anak) {
    if (a === null || a === undefined || a === false) continue;
    e.append(a instanceof Node ? a : document.createTextNode(String(a)));
  }
  return e;
}

function pesan(jenis, teks) {
  return el("div", { class: `pesan pesan-${jenis}`, role: jenis === "galat" ? "alert" : "status" }, teks);
}

function tampilkan(...isi) {
  const wadah = $("#hasil");
  wadah.replaceChildren(...isi);
}

// ---------------------------------------------------------------- kalimat alasan
function kalimatAlasan(h) {
  const host = el("code", { class: "host" }, h.host);
  const daftar = h.alasan.length ? el("ul", {}, ...h.alasan.map((a) => el("li", {}, a))) : null;
  if (h.phishing) {
    if (h.alasan.length) {
      return [
        el("p", {}, "Berdasarkan alamat ", host, ", tautan ini ",
          el("strong", {}, "terindikasi phishing"), " karena:"),
        daftar,
      ];
    }
    return [el("p", {}, "Berdasarkan alamat ", host, ", tautan ini ",
      el("strong", {}, "terindikasi phishing"),
      ". Tidak ada satu ciri yang mencolok, tetapi gabungan 15 ciri nama host mirip pola URL phishing pada data latih.")];
  }
  const isi = [el("p", {}, "Berdasarkan alamat ", host, ", pola nama host ",
    el("strong", {}, "tidak mirip phishing"),
    " pada data latih. Ini tidak menjamin tautan aman.")];
  if (h.alasan.length) isi.push(el("p", {}, "Meski begitu, tetap perhatikan:"), daftar);
  return isi;
}

// ---------------------------------------------------------------- kartu hasil
function kartuHasil(h) {
  const warna = h.phishing ? "merah" : "hijau";
  const label = h.phishing ? "Terindikasi phishing" : "Tidak terindikasi phishing";
  const tabelFitur = el("table", { class: "tabel tabel-kode" },
    el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Fitur"), el("th", { scope: "col" }, "Nilai"))),
    el("tbody", {}, ...h.fitur.map((f) => el("tr", {}, el("td", {}, f.nama), el("td", {}, String(f.nilai))))));

  const kartu = el("section", { class: `kartu ${warna}`, "aria-label": "Hasil pemeriksaan" },
    el("div", { class: "kartu-atas" },
      el("span", { class: "ikon", "aria-hidden": "true" }, h.phishing ? "✕" : "✓"),
      el("span", { class: "keputusan" }, label)),
    el("div", { class: "url-blok", "aria-label": "URL yang diperiksa" }, el("code", {}, h.url)),
    el("h3", {}, "Alasan"),
    ...kalimatAlasan(h),
    el("span", { class: "label-kecil" }, "Penjelasan perkiraan"),
    el("p", { class: "disclaimer" },
      "Alat ini menilai pola teks alamat saja, tanpa membuka situs. Hasil hijau ",
      el("strong", {}, "bukan"),
      " jaminan tautan aman, dan hasil merah bukan bukti pasti phishing. Model dilatih pada dataset PhiUSIIL dan bisa keliru pada pola baru. Jika ragu, jangan masukkan data pribadi dan verifikasi lewat situs resmi."));
  const detail = el("details", {}, el("summary", {}, "Lihat 15 fitur yang dihitung"), tabelFitur);
  return [kartu, detail];
}

// ---------------------------------------------------------------- periksa
let sedangMemeriksa = false;

async function periksa(url) {
  const teks = url.trim();
  // Validasi ringan di browser; server tetap memvalidasi ulang.
  if (!teks) return tampilkan(pesan("peringatan", "Masukkan alamat URL terlebih dahulu."));
  if (teks.length > PANJANG_MAKS) {
    return tampilkan(pesan("peringatan", "Alamat lebih dari 2.048 karakter, terlalu panjang untuk diperiksa."));
  }
  if (sedangMemeriksa) return;
  sedangMemeriksa = true;
  const tombol = $("#tombol-periksa");
  tombol.disabled = true;
  tombol.textContent = "Memeriksa…";
  tampilkan(pesan("netral", "Memeriksa pola alamat…"));
  try {
    const r = await fetch("/api/periksa", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: teks }),
      cache: "no-store",
      referrerPolicy: "no-referrer",
    });
    const h = await r.json().catch(() => ({}));
    if (h.status === "ok") tampilkan(...kartuHasil(h));
    else if (r.status >= 500 || h.status === "galat") {
      tampilkan(pesan("galat", h.pesan || "Terjadi kesalahan di server. Coba lagi beberapa saat lagi."));
    } else tampilkan(pesan("peringatan", h.pesan || "Permintaan tidak bisa diproses. Periksa alamat lalu coba lagi."));
  } catch {
    tampilkan(pesan("galat", "Tidak bisa menghubungi server. Periksa koneksi internet Anda lalu coba lagi."));
  } finally {
    sedangMemeriksa = false;
    tombol.disabled = false;
    tombol.textContent = "Periksa";
  }
}

$("#form-periksa").addEventListener("submit", (e) => {
  e.preventDefault();
  periksa($("#url").value);
});


// ---------------------------------------------------------------- info model
function angka(nilai, desimal = false) {
  if (nilai === null || nilai === undefined) return "belum diisi";
  if (desimal) return Number(nilai).toFixed(4).replace(".", ",");
  return Number(nilai).toLocaleString("id-ID");
}

function isiTabelArti(daftar) {
  $("#tabel-arti-fitur").replaceChildren(
    ...daftar.map((f) => el("tr", {}, el("td", {}, f), el("td", {}, ARTI_FITUR[f] || "-"))));
}

async function muatInfo() {
  const wadah = $("#info-model");
  isiTabelArti(Object.keys(ARTI_FITUR));
  try {
    const r = await fetch("/api/info", { cache: "no-store" });
    const d = await r.json();
    if (d.status !== "ok") {
      wadah.replaceChildren(pesan("galat", d.pesan || "Info model tidak bisa dimuat."));
      tampilkan(pesan("galat", d.pesan || "Aplikasi belum bisa dipakai."));
      return;
    }
    $("#banner-pratinjau").hidden = !d.pratinjau;
    for (const s of document.querySelectorAll(".isi-ambang")) s.textContent = String(d.ambang).replace(".", ",");
    isiTabelArti(d.fitur);
    const i = d.model_info;
    if (!i) {
      wadah.replaceChildren(pesan("peringatan", "Berkas model_info.json belum ada, jadi angka performa belum bisa ditampilkan."));
      return;
    }
    // Format model_info.json dari notebook Bab 5 Cell 16
    const m = i.metrik_data_uji || {};
    if (typeof m.Recall === "number") {
      const lolos = Math.round((1 - m.Recall) * 100);
      $("#ket-recall").textContent = `Pada data uji, sekitar ${lolos}% URL phishing lolos tanpa peringatan `
        + `(recall ${String(m.Recall.toFixed(4)).replace(".", ",")}), dan model juga bisa menandai situs sah.`;
    }
    const ukuran = i.ukuran_data || {};
    wadah.replaceChildren(
      el("ul", {},
        el("li", {}, el("strong", {}, "Nama model: "), i.nama_model || "belum diisi"),
        el("li", {}, el("strong", {}, "Skenario: "), i.skenario || "belum diisi"),
        el("li", {}, el("strong", {}, "Jumlah fitur: "), angka(Array.isArray(i.fitur) ? i.fitur.length : undefined)),
        el("li", {}, el("strong", {}, "Data latih: "), `${angka(ukuran.latih)} URL`),
        el("li", {}, el("strong", {}, "Data uji: "), `${angka(ukuran.uji)} URL`),
        el("li", {}, el("strong", {}, "Sumber data: "), "PhiUSIIL Phishing URL (Website) Dataset (Kaggle)")),
      el("table", { class: "tabel" },
        el("thead", {}, el("tr", {}, el("th", { scope: "col" }, "Metrik"), el("th", { scope: "col" }, "Nilai pada data uji"))),
        el("tbody", {}, ...["Akurasi", "Presisi", "Recall", "F1", "Macro F1", "ROC-AUC"]
          .map((k) => el("tr", {}, el("td", {}, k), el("td", {}, angka(m[k], true)))))));
  } catch {
    wadah.replaceChildren(pesan("galat", "Info model tidak bisa dimuat. Muat ulang halaman."));
  }
}

muatInfo();
