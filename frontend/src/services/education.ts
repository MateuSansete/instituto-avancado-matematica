import { useEffect, useState } from 'react'
import type { Course } from '../data/catalog'
import { apiRequest } from './api'

interface PublicClass {
  id: string
  name: string
  schedule: string
  class_id: number
  available_spots: number
}

interface PublicCourse {
  id: string
  name: string
  category: string
  goal: string
  description: string
  syllabus: string[]
  modality: string
  imageAlt: string
  groups: PublicClass[]
}

interface PublicPreEnrollment {
  id: number
}

function mapModality(modality: string): string {
  const labels: Record<string, string> = {
    PRESENCIAL: 'Presencial',
    ONLINE: 'On-line ao vivo',
    HIBRIDO: 'Híbrido',
  }
  return labels[modality] || modality
}

function mapCourse(course: PublicCourse): Course {
  return {
    ...course,
    modality: mapModality(course.modality),
    groups: course.groups.map(group => ({
      id: group.id,
      name: group.name,
      schedule: group.schedule,
      classId: group.class_id,
      availableSpots: group.available_spots,
    })),
  }
}

let coursesCache: Course[] | null = null
let coursesRequest: Promise<Course[]> | null = null

function loadCourses(): Promise<Course[]> {
  if (coursesCache) return Promise.resolve(coursesCache)
  if (!coursesRequest) {
    coursesRequest = apiRequest<PublicCourse[]>('/public/courses')
      .then(items => {
        coursesCache = items.map(mapCourse)
        return coursesCache
      })
      .catch(error => {
        coursesRequest = null
        throw error
      })
  }
  return coursesRequest
}

export function usePublicCourses() {
  const [courses, setCourses] = useState<Course[]>(coursesCache || [])
  const [loading, setLoading] = useState(!coursesCache)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    loadCourses().then(
      items => {
        if (active) {
          setCourses(items)
          setLoading(false)
        }
      },
      () => {
        if (active) {
          setError('Não foi possível carregar os cursos agora. Tente novamente em instantes.')
          setLoading(false)
        }
      },
    )
    return () => { active = false }
  }, [])

  return { courses, loading, error }
}

export const education = {
  findCourse: (id: string | null | undefined, courses: Course[]) =>
    courses.find(course => course.id === id),
  async register(data: Enrollment, courses: Course[]) {
    const course = this.findCourse(data.courseId, courses)
    if (!course) throw new Error('Selecione um curso válido.')
    const group = data.groupId ? course.groups.find(item => item.id === data.groupId) : undefined
    if (data.groupId && !group) throw new Error('Selecione uma turma válida para o curso escolhido.')

    return apiRequest<PublicPreEnrollment>('/public/pre-enrollments', {
      method: 'POST',
      body: JSON.stringify({
        fullName: data.fullName,
        email: data.email,
        phone: data.phone,
        courseId: data.courseId,
        ...(group ? { classId: String(group.classId) } : {}),
        notes: data.notes || null,
      }),
    })
  },
}

export interface Enrollment {
  fullName: string
  email: string
  phone: string
  courseId: string
  groupId: string
  notes: string
}
