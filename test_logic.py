import unittest
from datetime import date, datetime

import logic as lg


def data_uji():
    d = lg.buat_data_awal()
    lg.tambah_mahasiswa(d, "0110226001", "Andi")
    lg.tambah_mahasiswa(d, "0110226002", "Budi")
    # 25 Nov 2026 adalah hari Rabu
    lg.kelola_jadwal(d, "tambah", matkul={
        "kode": "DDP", "nama": "Dasar Pemrograman", "hari": "Rabu",
        "jam_mulai": "08:00", "durasi_menit": 100, "toleransi_menit": 10,
        "peserta": []})
    return d


class TesLogika(unittest.TestCase):
    def test_hitung_keterlambatan(self):
        f = lg.hitung_keterlambatan
        self.assertEqual(f("08:00", datetime(2026, 11, 25, 7, 50), 10), (lg.STATUS_TEPAT, 0))
        self.assertEqual(f("08:00", datetime(2026, 11, 25, 8, 10), 10), (lg.STATUS_TEPAT, 0))
        self.assertEqual(f("08:00", datetime(2026, 11, 25, 8, 10, 1), 10), (lg.STATUS_TERLAMBAT, 10))
        self.assertEqual(f("08:00", datetime(2026, 11, 25, 8, 25), 10), (lg.STATUS_TERLAMBAT, 25))

    def test_absensi_dan_aturan(self):
        d = data_uji()
        ok, _, rec = lg.catat_absensi(d, "0110226001", "DDP", datetime(2026, 11, 25, 8, 20))
        self.assertTrue(ok)
        self.assertEqual((rec["status"], rec["menit_terlambat"]), (lg.STATUS_TERLAMBAT, 20))
        self.assertFalse(lg.catat_absensi(d, "0110226001", "DDP", datetime(2026, 11, 25, 8, 30))[0])
        self.assertFalse(lg.catat_absensi(d, "0110226002", "DDP", datetime(2026, 11, 25, 7, 0))[0])
        self.assertFalse(lg.catat_absensi(d, "0110226002", "DDP", datetime(2026, 11, 25, 10, 0))[0])
        self.assertFalse(lg.catat_absensi(d, "0110226002", "DDP", datetime(2026, 11, 26, 8, 0))[0])
        self.assertFalse(lg.catat_absensi(d, "999999", "DDP", datetime(2026, 11, 25, 8, 0))[0])

    def test_rekap(self):
        d = data_uji()
        lg.catat_absensi(d, "0110226001", "DDP", datetime(2026, 11, 25, 8, 0))
        sebelum = lg.buat_rekap(d, date(2026, 11, 25), None, datetime(2026, 11, 25, 9, 0))
        self.assertEqual(lg.ringkas_rekap(sebelum)[lg.STATUS_BELUM], 1)
        setelah = lg.buat_rekap(d, date(2026, 11, 25), None, datetime(2026, 11, 25, 11, 0))
        r = lg.ringkas_rekap(setelah)
        self.assertEqual((r[lg.STATUS_TEPAT], r[lg.STATUS_TIDAK_HADIR]), (1, 1))

    def test_validasi_dan_login(self):
        d = data_uji()
        self.assertTrue(lg.tambah_mahasiswa(d, "abc", "X"))
        self.assertTrue(lg.tambah_mahasiswa(d, "0110226001", "Dobel"))
        self.assertTrue(lg.kelola_jadwal(d, "tambah", matkul={
            "kode": "X", "nama": "X1", "hari": "Rabu", "jam_mulai": "25:00",
            "durasi_menit": 100, "toleransi_menit": 10}))
        self.assertIsNotNone(lg.autentikasi(d, "Mahasiswa", "0110226001"))
        self.assertIsNone(lg.autentikasi(d, "Mahasiswa", "000"))
        self.assertIsNotNone(lg.autentikasi(d, "Admin", "admin", "admin123"))
        self.assertIsNone(lg.autentikasi(d, "Admin", "admin", "salah"))
        self.assertIsNone(lg.autentikasi(d, "Dosen", "admin", "admin123"))


if __name__ == "__main__":
    unittest.main()
