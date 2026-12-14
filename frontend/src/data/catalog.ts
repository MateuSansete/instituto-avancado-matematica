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
