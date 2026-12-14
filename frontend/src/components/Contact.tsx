import { useState } from 'react'
import { Link } from 'react-router-dom'
import { MapPin, MessageCircle, Monitor, Phone } from 'lucide-react'
import { contactConfig as config, whatsappHref } from '../data/config'

export function Contact() {
  const [message, setMessage] = useState(config.whatsappMessage)
  return <section id="contato" tabIndex={-1} className="contact-section">
    <div className="container-shell info-grid">
      <div><span className="category">{config.classification}</span><h2>Vamos conversar sobre o próximo passo</h2>
        <p className="lead">Pais, mães e responsáveis podem contar o que o estudante precisa e conhecer as opções de acompanhamento.</p>
        <dl className="contact-list">
        <div><MapPin/><dt>Endereço</dt><dd>{config.location}</dd></div>
        <div><Phone/><dt>Telefone / WhatsApp</dt><dd><a href={'tel:' + config.phoneLink}>{config.phone}</a></dd></div>
        <div><Monitor/><dt>Formatos de atendimento</dt><dd>{config.attendanceFormats.join(', ')}</dd></div>
      </dl></div>
      <div className="panel message-panel"><h3><MessageCircle/> WhatsApp</h3>
        <p>Personalize a mensagem e fale diretamente com o Instituto pelo WhatsApp.</p>
        <label htmlFor="mensagem">Mensagem para a equipe</label>
        <textarea id="mensagem" rows={4} maxLength={2000} value={message} onChange={e => setMessage(e.target.value)}/>
        <div className="contact-actions">
          <Link className="btn primary" to="/pre-matricula">Agendar atendimento</Link>
          <a className="btn secondary" target="_blank" rel="noreferrer" href={whatsappHref(message)}>Falar no WhatsApp</a>
        </div>
        <span className="contact-phone">{config.phone}</span>
      </div>
    </div>
  </section>
}
