import { useEffect, useRef } from 'react'
import { useIrisStore } from '../store'

interface Particle {
  x: number; y: number
  vx: number; vy: number
  radius: number; alpha: number
  color: string
}

const STATE_COLOR: Record<string, string> = {
  IDLE:      '#1a1a2e',
  PLANNING:  '#7c3aed',
  EXECUTING: '#00f5ff',
  SUCCESS:   '#00ff88',
  FAILED:    '#ff3366',
}

export default function ParticleField() {
  const canvasRef = useRef<HTMLCanvasElement>(null)
  const { status } = useIrisStore()
  const statusRef  = useRef(status)
  statusRef.current = status

  useEffect(() => {
    const canvas = canvasRef.current!
    const ctx    = canvas.getContext('2d')!
    let animId   = 0

    const resize = () => {
      canvas.width  = window.innerWidth
      canvas.height = window.innerHeight
    }
    resize()
    window.addEventListener('resize', resize)

    // mouse tracking
    let mouseX = -1000
    let mouseY = -1000
    const handleMouseMove = (e: MouseEvent) => {
      mouseX = e.clientX
      mouseY = e.clientY
    }
    const handleMouseLeave = () => {
      mouseX = -1000
      mouseY = -1000
    }
    window.addEventListener('mousemove', handleMouseMove)
    window.addEventListener('mouseleave', handleMouseLeave)

    // build particle pool
    const COUNT = 80
    const particles: Particle[] = Array.from({ length: COUNT }, () => ({
      x: Math.random() * canvas.width,
      y: Math.random() * canvas.height,
      vx: (Math.random() - 0.5) * 0.4,
      vy: (Math.random() - 0.5) * 0.4,
      radius: Math.random() * 1.5 + 0.5,
      alpha: Math.random() * 0.5 + 0.1,
      color: '#00f5ff',
    }))

    const draw = () => {
      const st    = statusRef.current
      const color = STATE_COLOR[st] ?? '#1a1a2e'
      const speed = st === 'EXECUTING' ? 2.5 : st === 'PLANNING' ? 1.5 : 1.0

      ctx.clearRect(0, 0, canvas.width, canvas.height)

      // update + draw particles
      for (const p of particles) {
        p.color = color
        p.x += p.vx * speed
        p.y += p.vy * speed

        // mouse repel
        const dxMouse = p.x - mouseX
        const dyMouse = p.y - mouseY
        const distMouse = Math.sqrt(dxMouse * dxMouse + dyMouse * dyMouse)
        if (distMouse < 150) {
          const force = (150 - distMouse) / 150
          p.x += (dxMouse / distMouse) * force * 4
          p.y += (dyMouse / distMouse) * force * 4
        }

        if (p.x < 0) p.x = canvas.width
        if (p.x > canvas.width) p.x = 0
        if (p.y < 0) p.y = canvas.height
        if (p.y > canvas.height) p.y = 0

        ctx.beginPath()
        ctx.arc(p.x, p.y, p.radius, 0, Math.PI * 2)
        ctx.fillStyle = color + Math.round(p.alpha * 255).toString(16).padStart(2, '0')
        ctx.fill()
      }

      // draw connection lines between nearby particles
      for (let i = 0; i < particles.length; i++) {
        for (let j = i + 1; j < particles.length; j++) {
          const dx   = particles[i].x - particles[j].x
          const dy   = particles[i].y - particles[j].y
          const dist = Math.sqrt(dx * dx + dy * dy)
          if (dist < 120) {
            ctx.beginPath()
            ctx.moveTo(particles[i].x, particles[i].y)
            ctx.lineTo(particles[j].x, particles[j].y)
            const lineAlpha = (1 - dist / 120) * 0.15 * (st === 'EXECUTING' ? 2 : 1)
            ctx.strokeStyle = color + Math.round(lineAlpha * 255).toString(16).padStart(2, '0')
            ctx.lineWidth   = 0.5
            ctx.stroke()
          }
        }
      }

      animId = requestAnimationFrame(draw)
    }

    draw()
    return () => {
      cancelAnimationFrame(animId)
      window.removeEventListener('resize', resize)
      window.removeEventListener('mousemove', handleMouseMove)
      window.removeEventListener('mouseleave', handleMouseLeave)
    }
  }, [])

  return (
    <canvas
      ref={canvasRef}
      style={{
        position: 'fixed', inset: 0,
        pointerEvents: 'none', zIndex: 0,
      }}
    />
  )
}
