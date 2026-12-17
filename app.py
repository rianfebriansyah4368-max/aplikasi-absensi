"""SmartAttend - Aplikasi Absensi dan Monitoring Keterlambatan Mahasiswa.

Jalankan dengan:  streamlit run app.py
"""
from datetime import time

import pandas as pd
import streamlit as st

import logic as lg
import ui


def ambil_secret(nama, bawaan):
    try:
        return st.secrets[nama]
    except Exception:
        return bawaan


def format_waktu(w):
    return f"{lg.HARI[w.weekday()]}, {w:%d-%m-%Y %H:%M:%S} WIB"


# --------------------------------------------------------------------------
# Login
# --------------------------------------------------------------------------
def tampilan_login(data):
    _, tengah, _ = st.columns([1, 1.4, 1])
    with tengah:
        st.write("")
        ui.header_login()
        peran = st.radio("Masuk sebagai", lg.PERAN, horizontal=True)
        with st.form("form_login"):
            if peran == "Mahasiswa":
                identitas = st.text_input("NIM", placeholder="Contoh: 0110226003")
                sandi = None
            else:
                identitas = st.text_input("Username")
                sandi = st.text_input("Kata sandi", type="password")
            masuk = st.form_submit_button("Masuk", type="primary",
                                          use_container_width=True)
        if masuk:
            user = lg.autentikasi(data, peran, identitas.strip(), sandi)
            if user:
                st.session_state.user = user
                st.rerun()
            elif peran == "Mahasiswa" and not data["mahasiswa"]:
                st.error("Belum ada mahasiswa terdaftar. Minta admin menambahkan data.")
            else:
                st.error("Data login tidak ditemukan atau kata sandi salah.")


# --------------------------------------------------------------------------
# Mahasiswa: absensi
# --------------------------------------------------------------------------
def tampilan_absensi(data, user):
    nim = user["id"]
    ui.hero(f"Halo, {user['nama']}",
            f"NIM {nim} · {format_waktu(lg.sekarang(data))}",
            ikon="waving_hand")

    pilihan = [m for m in lg.jadwal_hari_ini(data, lg.sekarang(data).date())
               if not m["peserta"] or nim in m["peserta"]]
    if not pilihan:
        st.info("Tidak ada mata kuliah terjadwal untuk Anda hari ini.")
    else:
        kode = st.selectbox(
            "Pilih mata kuliah",
            [m["kode"] for m in pilihan],
            format_func=lambda k: "{} - {} (mulai {}, toleransi {} menit)".format(
                k, lg.cari_matkul(data, k)["nama"],
                lg.cari_matkul(data, k)["jam_mulai"],
                lg.cari_matkul(data, k)["toleransi_menit"]),
        )
        mk = lg.MataKuliah.dari_dict(lg.cari_matkul(data, kode))
        kini = lg.sekarang(data)
        buka = mk.mulai(kini.date()) - lg.timedelta(minutes=lg.BUKA_SEBELUM_MENIT)
        if lg.sudah_absen(data, nim, kode, kini.date()):
            sesi = ("Sudah absen", "ok")
        elif kini < buka:
            sesi = (f"Dibuka {buka:%H:%M}", "warn")
        elif kini > mk.selesai(kini.date()):
            sesi = ("Absensi ditutup", "off")
        else:
            sesi = ("Absensi dibuka", "ok")
        ui.kartu_info(mk.nama, [
            (f"Mulai {mk.jam_mulai}", "", "schedule"),
            (f"Durasi {mk.durasi_menit} menit", "", "timer"),
            (f"Toleransi {mk.toleransi_menit} menit", "", "check_circle"),
            sesi,
        ])
        if st.button("Absen sekarang", type="primary"):
            ok, pesan, rec = lg.catat_absensi(data, nim, kode, lg.sekarang(data))
            if ok:
                lg.simpan_data(data)
                if rec["status"] == lg.STATUS_TEPAT:
                    st.success(pesan)
                else:
                    st.warning(pesan)
            else:
                st.error(pesan)

    st.markdown("#### Riwayat absensi Anda")
    riwayat = [
        {"Tanggal": a["tanggal"], "Mata Kuliah": lg.cari_matkul(data, a["kode"])["nama"],
         "Jam Absen": a["waktu"], "Status": a["status"],
         "Menit Terlambat": a["menit_terlambat"]}
        for a in reversed(data["absensi"])
        if a["nim"] == nim and lg.cari_matkul(data, a["kode"])
    ]
    if riwayat:
        st.dataframe(ui.tabel_status(pd.DataFrame(riwayat)),
                     use_container_width=True, hide_index=True)
    else:
        st.caption("Belum ada riwayat absensi.")


# --------------------------------------------------------------------------
# Dosen/Admin: dashboard dan rekap
# --------------------------------------------------------------------------
def tampilan_dashboard(data):
    sekarang = lg.sekarang(data)
    ui.hero("Dashboard dan Rekap Absensi",
            f"Pantau kehadiran dan keterlambatan mahasiswa · {format_waktu(sekarang)}")
    kol1, kol2 = st.columns(2)
    tgl = kol1.date_input("Tanggal", value=sekarang.date())
    kode = kol2.selectbox(
        "Mata kuliah", [None] + [m["kode"] for m in data["matkul"]],
        format_func=lambda k: "Semua mata kuliah" if k is None
        else f"{k} - {lg.cari_matkul(data, k)['nama']}",
    )
    baris = lg.buat_rekap(data, tgl, kode, sekarang)
    if not baris:
        st.info("Tidak ada jadwal kuliah (atau peserta) pada tanggal dan pilihan tersebut.")
    else:
        r = lg.ringkas_rekap(baris)
        ui.kartu_metrik([
            ("Peserta", r["Peserta"], "indigo"),
            (lg.STATUS_TEPAT, r[lg.STATUS_TEPAT], "hijau"),
            (lg.STATUS_TERLAMBAT, r[lg.STATUS_TERLAMBAT], "kuning"),
            (lg.STATUS_TIDAK_HADIR, r[lg.STATUS_TIDAK_HADIR], "merah"),
            (lg.STATUS_BELUM, r[lg.STATUS_BELUM], "abu"),
        ])
        df = pd.DataFrame(baris)
        st.dataframe(ui.tabel_status(df), use_container_width=True, hide_index=True)
        st.bar_chart(df["Status"].value_counts(), color="#4F46E5")
        st.download_button(
            "Unduh rekap (CSV)", df.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"rekap_{tgl.isoformat()}.csv", mime="text/csv")

    st.markdown("#### Monitoring keterlambatan per mahasiswa")
    mon = lg.monitoring_mahasiswa(data)
    if mon:
        st.dataframe(pd.DataFrame(mon), use_container_width=True, hide_index=True)
    else:
        st.caption("Belum ada data mahasiswa.")


# --------------------------------------------------------------------------
# Admin: kelola data
# --------------------------------------------------------------------------
def tab_mahasiswa(data):
    with st.form("form_mhs", clear_on_submit=True):
        c1, c2 = st.columns(2)
        nim = c1.text_input("NIM")
        nama = c2.text_input("Nama")
        kirim = st.form_submit_button("Tambah mahasiswa", type="primary")
    if kirim:
        galat = lg.tambah_mahasiswa(data, nim, nama)
        if galat:
            for g in galat:
                st.error(g)
        else:
            lg.simpan_data(data)
            st.success("Mahasiswa ditambahkan.")
    if data["mahasiswa"]:
        st.dataframe(pd.DataFrame(data["mahasiswa"]), use_container_width=True,
                     hide_index=True)
        pilih = st.selectbox(
            "Hapus mahasiswa", [m["nim"] for m in data["mahasiswa"]],
            format_func=lambda n: f"{n} - {lg.cari_mahasiswa(data, n)['nama']}")
        if st.button("Hapus mahasiswa terpilih"):
            lg.hapus_mahasiswa(data, pilih)
            lg.simpan_data(data)
            st.rerun()
    else:
        st.caption("Belum ada mahasiswa.")


def form_matkul(data, awal, kunci, tombol):
    """Form tambah/ubah mata kuliah. `awal` berisi nilai bawaan (atau None)."""
    nim_semua = [m["nim"] for m in data["mahasiswa"]]
    with st.form(f"form_mk_{kunci}"):
        c1, c2 = st.columns(2)
        kode = c1.text_input("Kode", value=awal["kode"] if awal else "",
                             disabled=awal is not None)
        nama = c2.text_input("Nama mata kuliah", value=awal["nama"] if awal else "")
        c3, c4, c5, c6 = st.columns(4)
        hari = c3.selectbox("Hari", lg.HARI,
                            index=lg.HARI.index(awal["hari"]) if awal else 0)
        jam = c4.time_input("Jam mulai",
                            value=lg.parse_jam(awal["jam_mulai"]) if awal else time(8, 0),
                            step=300)
        durasi = c5.number_input("Durasi (menit)", 10, 480,
                                 awal["durasi_menit"] if awal else 100)
        toleransi = c6.number_input("Toleransi (menit)", 0, 120,
                                    awal["toleransi_menit"] if awal else 10)
        peserta = st.multiselect(
            "Peserta (kosong = semua mahasiswa)", nim_semua,
            default=[p for p in (awal["peserta"] if awal else []) if p in nim_semua],
            format_func=lambda n: f"{n} - {lg.cari_mahasiswa(data, n)['nama']}")
        kirim = st.form_submit_button(tombol, type="primary")
    if kirim:
        mk = {"kode": awal["kode"] if awal else kode, "nama": nama, "hari": hari,
              "jam_mulai": jam.strftime("%H:%M"), "durasi_menit": int(durasi),
              "toleransi_menit": int(toleransi), "peserta": peserta}
        galat = lg.kelola_jadwal(data, "ubah" if awal else "tambah", matkul=mk)
        if galat:
            for g in galat:
                st.error(g)
        else:
            lg.simpan_data(data)
            st.success("Mata kuliah disimpan.")
            st.rerun()


def tab_matkul(data):
    st.markdown("**Tambah mata kuliah**")
    form_matkul(data, None, "baru", "Tambah mata kuliah")
    if not data["matkul"]:
        st.caption("Belum ada mata kuliah.")
        return
    df = pd.DataFrame(data["matkul"])
    df["peserta"] = df["peserta"].apply(lambda p: "Semua" if not p else f"{len(p)} orang")
    st.dataframe(df, use_container_width=True, hide_index=True)
    kode = st.selectbox("Ubah / hapus mata kuliah", [m["kode"] for m in data["matkul"]],
                        format_func=lambda k: f"{k} - {lg.cari_matkul(data, k)['nama']}")
    with st.expander("Ubah jadwal & toleransi"):
        form_matkul(data, lg.cari_matkul(data, kode), f"ubah_{kode}", "Simpan perubahan")
    if st.button("Hapus mata kuliah terpilih"):
        lg.kelola_jadwal(data, "hapus", kode=kode)
        lg.simpan_data(data)
        st.rerun()


def tab_pengaturan(data):
    sekarang = lg.sekarang(data)
    st.markdown("**Waktu simulasi (untuk demo/uji)**")
    st.caption(f"Waktu aplikasi saat ini: {format_waktu(sekarang)}")
    c1, c2 = st.columns(2)
    tgl = c1.date_input("Tanggal simulasi", value=sekarang.date(), key="sim_tgl")
    jam = c2.time_input("Jam simulasi", value=sekarang.time().replace(second=0),
                        key="sim_jam")
    t1, t2 = st.columns(2)
    if t1.button("Terapkan waktu simulasi"):
        lg.atur_waktu_simulasi(data, lg.datetime.combine(tgl, jam))
        lg.simpan_data(data)
        st.rerun()
    if t2.button("Kembali ke waktu nyata"):
        lg.atur_waktu_simulasi(data, None)
        lg.simpan_data(data)
        st.rerun()

    st.divider()
    st.markdown("**Data contoh**")
    if st.button("Isi data contoh (84 mahasiswa, 2 mata kuliah hari ini)"):
        lg.isi_data_contoh(data, lg.sekarang(data))
        lg.simpan_data(data)
        st.success("Data contoh ditambahkan.")

    st.divider()
    st.markdown("**Ganti kata sandi**")
    with st.form("form_sandi", clear_on_submit=True):
        akun = st.selectbox("Akun", [p["username"] for p in data["pengguna"]])
        baru = st.text_input("Kata sandi baru", type="password")
        kirim = st.form_submit_button("Simpan kata sandi")
    if kirim:
        galat = lg.ganti_sandi(data, akun, baru)
        if galat:
            st.error(galat)
        else:
            lg.simpan_data(data)
            st.success("Kata sandi diganti.")

    st.divider()
    st.markdown("**Reset absensi**")
    yakin = st.checkbox("Saya yakin ingin menghapus seluruh catatan absensi")
    if st.button("Hapus semua absensi", disabled=not yakin):
        data["absensi"] = []
        lg.simpan_data(data)
        st.success("Seluruh catatan absensi dihapus.")


def tampilan_admin(data):
    ui.hero("Kelola Data", "Atur mahasiswa, mata kuliah, jadwal, dan pengaturan aplikasi")
    tab1, tab2, tab3 = st.tabs(["Mahasiswa", "Mata Kuliah & Jadwal", "Pengaturan"])
    with tab1:
        tab_mahasiswa(data)
    with tab2:
        tab_matkul(data)
    with tab3:
        tab_pengaturan(data)


# --------------------------------------------------------------------------
# Main
# --------------------------------------------------------------------------
def main():
    st.set_page_config(page_title="SmartAttend", page_icon=":material/schedule:", layout="wide")
    ui.pasang_tema()
    data =lg.muat_data(ambil_secret("ADMIN_PASSWORD", "admin123"),
                        ambil_secret("DOSEN_PASSWORD", "dosen123"))
    user = st.session_state.get("user")
    if not user:
        tampilan_login(data)
        return

    with st.sidebar:
        ui.brand_sidebar(user["nama"], user["peran"])
        if user["peran"] == "Admin":
            menu = st.radio("Menu", ["Dashboard", "Kelola Data"])
        else:
            menu = "Dashboard" if user["peran"] == "Dosen" else "Absensi"
        if st.button("Keluar", use_container_width=True):
            st.session_state.user = None
            st.rerun()

    if user["peran"] == "Mahasiswa":
        tampilan_absensi(data, user)
    elif menu == "Kelola Data":
        tampilan_admin(data)
    else:
        tampilan_dashboard(data)


main()
