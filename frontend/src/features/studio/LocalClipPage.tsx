import { useEffect, useMemo, useRef, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { Btn } from '../../ui'

function youtubeId(value: string): string {
  try {
    const url = new URL(value.trim())
    if (url.hostname === 'youtu.be') return url.pathname.split('/').filter(Boolean)[0] || ''
    if (!/(^|\\.)youtube\\.com$/.test(url.hostname)) return ''
    if (url.pathname === '/watch') return url.searchParams.get('v') || ''
    const parts = url.pathname.split('/').filter(Boolean)
    return ['embed', 'shorts', 'live'].includes(parts[0]) ? parts[1] || '' : ''
  } catch {
    return ''
  }
}

function seconds(value: string): number {
  const normalized = value.trim().replace(',', '.')
  if (!normalized) return 0
  const parts = normalized.split(':')
  if (parts.length > 3 || parts.some(part => part.trim() === '')) return Number.NaN
  const values = parts.map(Number)
  if (values.some(part => !Number.isFinite(part) || part < 0)) return Number.NaN
  if (parts.length === 1) return values[0]
  if (parts.length === 2) return values[0] * 60 + values[1]
  return values[0] * 3600 + values[1] * 60 + values[2]
}

function timecode(value: number): string {
  if (!Number.isFinite(value) || value < 0) return '00:00'
  const total = Math.floor(value)
  const hours = Math.floor(total / 3600)
  const minutes = Math.floor((total % 3600) / 60)
  const secs = total % 60
  return hours > 0
    ? [hours, String(minutes).padStart(2, '0'), String(secs).padStart(2, '0')].join(':')
    : [String(minutes).padStart(2, '0'), String(secs).padStart(2, '0')].join(':')
}

export default function LocalClipPage() {
  const navigate = useNavigate()
  const videoRef = useRef<HTMLVideoElement>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])
  const [youtubeUrl, setYoutubeUrl] = useState('')
  const [youtubePreview, setYoutubePreview] = useState(false)
  const [file, setFile] = useState<File | null>(null)
  const [fileUrl, setFileUrl] = useState('')
  const [start, setStart] = useState('00:00')
  const [end, setEnd] = useState('00:15')
  const [duration, setDuration] = useState(0)
  const [busy, setBusy] = useState(false)
  const [message, setMessage] = useState('')

  const id = useMemo(() => youtubeId(youtubeUrl), [youtubeUrl])
  const startSec = seconds(start)
  const endSec = seconds(end)
  const validRange = endSec > startSec && (!duration || endSec <= duration)

  useEffect(() => () => {
    if (fileUrl) URL.revokeObjectURL(fileUrl)
    recorderRef.current?.stop()
  }, [fileUrl])

  const loadFile = (next: File | null) => {
    setMessage('')
    setFile(next)
    setDuration(0)
    setStart('00:00')
    setEnd('00:15')
    setFileUrl(next ? URL.createObjectURL(next) : '')
  }

  const previewLocal = async () => {
    const video = videoRef.current
    if (!video || !validRange) return
    setMessage('')
    video.currentTime = startSec
    try {
      await video.play()
      const stopAtEnd = () => {
        if (video.currentTime >= endSec) {
          video.pause()
          video.removeEventListener('timeupdate', stopAtEnd)
        }
      }
      video.addEventListener('timeupdate', stopAtEnd)
    } catch {
      setMessage('Pratinjau tidak dapat diputar. Tekan tombol play pada video.')
    }
  }

  const exportLocal = async () => {
    const video = videoRef.current
    if (!video || !file || !validRange) return
    if (typeof MediaRecorder === 'undefined' || typeof video.captureStream !== 'function') {
      setMessage('Browser ini belum mendukung ekspor lokal. Coba Chrome versi terbaru pada perangkat Android/desktop.')
      return
    }
    const mime = ['video/webm;codecs=vp9,opus', 'video/webm;codecs=vp8,opus', 'video/webm'].find(type => MediaRecorder.isTypeSupported(type))
    if (!mime) {
      setMessage('Format ekspor WebM tidak didukung browser ini.')
      return
    }

    setBusy(true)
    setMessage('Sedang memproses video di perangkat ini. Jangan tutup halaman.')
    chunksRef.current = []
    try {
      video.pause()
      video.currentTime = startSec
      await new Promise<void>((resolve, reject) => {
        if (Math.abs(video.currentTime - startSec) < 0.05 && video.readyState >= 2) resolve()
        else {
          const done = () => { video.removeEventListener('seeked', done); resolve() }
          const fail = () => { video.removeEventListener('error', fail); reject(new Error('Video gagal dibaca.')) }
          video.addEventListener('seeked', done, { once: true })
          video.addEventListener('error', fail, { once: true })
        }
      })

      const stream = video.captureStream()
      const recorder = new MediaRecorder(stream, { mimeType: mime })
      recorderRef.current = recorder
      recorder.ondataavailable = event => { if (event.data.size) chunksRef.current.push(event.data) }
      recorder.onerror = () => setMessage('Perekaman gagal. Coba file video lain atau browser terbaru.')
      recorder.onstop = () => {
        stream.getTracks().forEach(track => track.stop())
        const blob = new Blob(chunksRef.current, { type: mime })
        if (blob.size) {
          const url = URL.createObjectURL(blob)
          const anchor = document.createElement('a')
          anchor.href = url
          anchor.download = (file.name.replace(/\\.[^.]+$/, '') || 'autoclip') + '-clip.webm'
          anchor.click()
          window.setTimeout(() => URL.revokeObjectURL(url), 30000)
          setMessage('Selesai. Klip WebM sudah diunduh ke perangkat.')
        } else {
          setMessage('File hasil kosong. Coba rentang waktu yang berbeda.')
        }
        setBusy(false)
        recorderRef.current = null
      }
      recorder.start(250)
      video.ontimeupdate = () => {
        if (video.currentTime >= endSec) {
          video.pause()
          video.ontimeupdate = null
          if (recorder.state !== 'inactive') recorder.stop()
        }
      }
      video.onended = () => { if (recorder.state !== 'inactive') recorder.stop() }
      await video.play()
    } catch (error) {
      recorderRef.current?.state !== 'inactive' && recorderRef.current?.stop()
      setBusy(false)
      setMessage(error instanceof Error ? error.message : 'Tidak dapat memproses video.')
    }
  }

  const stopExport = () => {
    const recorder = recorderRef.current
    if (recorder && recorder.state !== 'inactive') recorder.stop()
    const video = videoRef.current
    if (video) { video.pause(); video.ontimeupdate = null; video.onended = null }
  }

  const youtubeEmbed = id && youtubePreview
    ? `https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?start=${Math.floor(startSec)}&end=${Math.floor(endSec)}&rel=0`
    : ''

  return <main style={{ maxWidth: 900, margin: '0 auto', padding: '24px 16px 56px', color: 'var(--ac-ink)' }}>
    <button onClick={() => navigate('/')} style={{ border: 0, background: 'transparent', color: 'var(--ac-muted)', cursor: 'pointer', marginBottom: 18 }}>‹ Kembali ke proyek</button>
    <h1 style={{ fontSize: 26, marginBottom: 8 }}>AutoClip Studio — Pemotong Lokal</h1>
    <p style={{ color: 'var(--ac-sub)', marginBottom: 22 }}>Atur waktu mulai dan selesai. Pemrosesan file dilakukan langsung di browser; video tidak diunggah ke server.</p>

    <section style={{ border: '1px solid var(--ac-line)', borderRadius: 16, padding: 18, marginBottom: 18, background: 'var(--ac-card)' }}>
      <h2 style={{ fontSize: 18, marginBottom: 10 }}>1. Pratinjau tautan YouTube</h2>
      <label style={{ display: 'block', fontSize: 13, color: 'var(--ac-sub)', marginBottom: 6 }}>Tempel tautan YouTube</label>
      <div style={{ display: 'flex', gap: 8, flexWrap: 'wrap' }}>
        <input value={youtubeUrl} onChange={e => { setYoutubeUrl(e.target.value); setYoutubePreview(false) }} placeholder="https://youtu.be/..." style={{ flex: '1 1 260px', minWidth: 0, padding: 12, borderRadius: 10, border: '1px solid var(--ac-line)', background: 'var(--ac-bg)', color: 'var(--ac-ink)' }} />
        <Btn onClick={() => setYoutubePreview(!!id)} disabled={!id}>Muat preview</Btn>
        {id && <a href={`https://www.youtube.com/watch?v=${encodeURIComponent(id)}&t=${Math.floor(startSec)}s`} target="_blank" rel="noreferrer" style={{ alignSelf: 'center' }}>Buka YouTube</a>}
      </div>
      {youtubePreview && youtubeEmbed && <div style={{ marginTop: 14, aspectRatio: '16 / 9', background: '#000', borderRadius: 12, overflow: 'hidden' }}>
        <iframe title="Pratinjau YouTube" src={youtubeEmbed} allow="accelerometer; autoplay; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" allowFullScreen style={{ width: '100%', height: '100%', border: 0 }} />
      </div>}
      <p style={{ color: 'var(--ac-muted)', fontSize: 12, marginTop: 10 }}>YouTube dapat dipratinjau dan dibuka pada waktu pilihan. Untuk mengekspor klip, gunakan file video milik Anda di bagian berikutnya.</p>
    </section>

    <section style={{ border: '1px solid var(--ac-line)', borderRadius: 16, padding: 18, marginBottom: 18, background: 'var(--ac-card)' }}>
      <h2 style={{ fontSize: 18, marginBottom: 10 }}>2. Pilih file video untuk dipotong</h2>
      <input type="file" accept="video/*" onChange={e => loadFile(e.target.files?.[0] || null)} />
      {fileUrl && <video ref={videoRef} src={fileUrl} controls playsInline preload="metadata" onLoadedMetadata={e => { const d = e.currentTarget.duration; setDuration(Number.isFinite(d) ? d : 0); setEnd(timecode(Math.min(15, Math.floor(d) || 15))) }} style={{ width: '100%', maxHeight: 420, marginTop: 14, borderRadius: 12, background: '#000' }} />}
      {duration > 0 && <p style={{ color: 'var(--ac-muted)', fontSize: 12, marginTop: 6 }}>Durasi video: {duration.toFixed(1)} detik</p>}
    </section>

    <section style={{ border: '1px solid var(--ac-line)', borderRadius: 16, padding: 18, background: 'var(--ac-card)' }}>
      <h2 style={{ fontSize: 18, marginBottom: 12 }}>3. Atur waktu & potong klip</h2>
      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fit, minmax(130px, 1fr))', gap: 12 }}>
        <label style={{ fontSize: 13, color: 'var(--ac-sub)' }}>Mulai (mm:ss atau detik)
          <input type="text" inputMode="decimal" value={start} onChange={e => setStart(e.target.value)} placeholder="00:10" style={{ display: 'block', width: '100%', padding: 12, marginTop: 6, borderRadius: 10, border: '1px solid var(--ac-line)', background: 'var(--ac-bg)', color: 'var(--ac-ink)' }} />
        </label>
        <label style={{ fontSize: 13, color: 'var(--ac-sub)' }}>Selesai (mm:ss atau detik)
          <input type="text" inputMode="decimal" value={end} onChange={e => setEnd(e.target.value)} placeholder="00:30" style={{ display: 'block', width: '100%', padding: 12, marginTop: 6, borderRadius: 10, border: '1px solid var(--ac-line)', background: 'var(--ac-bg)', color: 'var(--ac-ink)' }} />
        </label>
      </div>
      <p style={{ color: 'var(--ac-sub)', fontSize: 13, margin: '12px 0' }}>Durasi klip: {Math.max(0, endSec - startSec).toFixed(1)} detik</p>
      {!validRange && <p role="alert" style={{ color: '#e66a5c', marginBottom: 12 }}>Format waktu gunakan detik (mis. 12.5) atau mm:ss (mis. 00:12). Waktu selesai harus lebih besar dari waktu mulai dan tidak boleh melebihi durasi video.</p>}
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10, marginBottom: 12 }}>
        <Btn disabled={!file || !videoRef.current} onClick={() => { if (videoRef.current) setStart(timecode(videoRef.current.currentTime)) }}>Mulai: posisi sekarang</Btn>
        <Btn disabled={!file || !videoRef.current} onClick={() => { if (videoRef.current) setEnd(timecode(videoRef.current.currentTime)) }}>Selesai: posisi sekarang</Btn>
      </div>
      <div style={{ display: 'flex', flexWrap: 'wrap', gap: 10 }}>
        <Btn disabled={!file || !validRange || busy} onClick={() => void previewLocal()}>Putar segmen</Btn>
        <Btn variant="cta" disabled={!file || !validRange || busy} loading={busy} onClick={() => void exportLocal()}>Potong & unduh WebM</Btn>
        {busy && <Btn onClick={stopExport}>Batalkan</Btn>}
      </div>
      {message && <p role="status" style={{ marginTop: 14, color: 'var(--ac-sub)' }}>{message}</p>}
      <p style={{ color: 'var(--ac-muted)', fontSize: 12, marginTop: 14 }}>Catatan: ekspor memakai perekaman playback browser sehingga proses berjalan secara real-time dan hasilnya WebM, bukan MP4. Pastikan layar tetap aktif sampai selesai.</p>
    </section>
  </main>
}
