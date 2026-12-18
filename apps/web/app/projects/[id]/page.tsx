import { ProjectView } from "@/components/projects/ProjectView";

// F2 프로젝트 대화 (/projects/[id]). Next 15: params는 Promise
export default async function ProjectPage({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <ProjectView key={id} id={id} />; // key: 프로젝트가 바뀌면 채팅 상태를 새로 (remount)
}
