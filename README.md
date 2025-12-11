# Sistem Data Siswa - Tugas Besar Cloud Computing

Sistem manajemen data siswa berbasis **Microservices** yang aman, terukur, dan modern. Proyek ini dibangun untuk memenuhi Tugas Besar mata kuliah Cloud Computing, dengan fitur lengkap mulai dari autentikasi JWT, manajemen role (Admin/User), hingga sinkronisasi data antar-service.

Kelompok :
- Raihan Ramadhan Setiawan
- Muhammad Haikal Anwar
- Naudal Fawwaz Munarto
- Kevin Mahardika Zebua

Login admin menggunakan "admin" dan password "admin123"

---

## Arsitektur Sistem

Aplikasi ini tidak dibangun secara monolitik, melainkan dipecah menjadi service-service independen yang berjalan di atas container **Docker**:

| Service | Teknologi | Deskripsi | Port |
| :--- | :--- | :--- | :--- |
| **Frontend Service** | Nginx, HTML5, Tailwind CSS | Antarmuka pengguna (UI) modern dan responsif. | `8080` |
| **Auth Service** | Python Flask, JWT, BCrypt | Menangani Login, Register akun, dan Keamanan. | `5001` |
| **Student Service** | Python Flask | Menangani CRUD data siswa utama. | `5002` |
| **Database User** | PostgreSQL 13 | Database khusus menyimpan akun login. | `5432` (Internal) |
| **Database Student** | PostgreSQL 13 | Database khusus menyimpan profil siswa. | `5432` (Internal) |
| **Adminer** | Adminer (PHP) | GUI untuk mengelola database secara visual. | `8081` |

---

## Cara Menjalankan (Local Environment)

### Prasyarat
- Docker Desktop (Running)
- Git (Opsional)

### Langkah Instalasi
1. **Clone Repository** (atau extract folder zip):
   ```bash
   git clone [https://github.com/username-anda/tubes-cloud-siswa.git](https://github.com/username-anda/tubes-cloud-siswa.git)
   cd tubes-cloud-siswa