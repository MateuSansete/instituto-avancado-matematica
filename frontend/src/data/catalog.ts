export interface ClassGroup {
  id: string
  name: string
  schedule: string
  classId: number
  availableSpots: number
}

export interface Course {
  id: string
  name: string
  category: string
  goal: string
  description: string
  syllabus: string[]
  modality: string
  imageAlt: string
  groups: ClassGroup[]
}

export const courseAudiences: Record<string, string> = {
  'matematica-basica': 'Ensino Fundamental I e II',
  calculo: 'Ensino Médio',
  'enem-e-vestibulares': 'PAS, ENEM e vestibulares',
}

export const learningApproach = [
  {
    title: 'Diagnóstico de base e lacunas',
    description: 'Identificamos os pontos que dificultam a aprendizagem, do Fundamental I e II ao Ensino Médio.',
  },
  {
    title: 'Acompanhamento próximo',
    description: 'Explicações passo a passo ajudam o estudante a compreender o raciocínio e ganhar autonomia nos estudos.',
  },
  {
    title: 'Foco em metas reais',
    description: 'O plano acompanha as necessidades escolares ou direciona a preparação para PAS, ENEM e vestibulares.',
  },
  {
    title: 'Flexibilidade de atendimento',
    description: 'Escolha entre turmas presenciais na R. das Paineiras e aulas remotas ou online ao vivo.',
  },
]
