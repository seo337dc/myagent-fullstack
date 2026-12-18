import { PageViewer } from "@/components/pages/PageViewer";

// F12 페이지 보기 (/p/[id])
export default async function PageView({ params }: { params: Promise<{ id: string }> }) {
  const { id } = await params;
  return <PageViewer id={id} />;
}
