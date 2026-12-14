export const contactConfig = {
  institution: 'Instituto Avançado de Matemática',
  classification: 'Escola particular',
  location: 'R. das Paineiras',
  phone: '(61) 99921-0179',
  phoneLink: '+5561999210179',
  whatsapp: '5561999210179',
  attendanceFormats: [
    'Presencial — R. das Paineiras',
    'Remoto',
    'Online ao vivo',
  ],
  whatsappMessage: 'Olá! Gostaria de agendar um atendimento e conhecer as turmas do Instituto Avançado de Matemática.',
}

export function whatsappHref(message: string = contactConfig.whatsappMessage) {
  return `https://wa.me/${contactConfig.whatsapp}?text=${encodeURIComponent(message.trim() || contactConfig.whatsappMessage)}`
}
