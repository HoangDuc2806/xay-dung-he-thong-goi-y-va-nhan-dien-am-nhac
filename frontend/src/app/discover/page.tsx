import { AuthGate } from "@/components/auth-gate";
import { PageHeader } from "@/components/page-header";
import { SpotifySuggestions } from "@/components/spotify-suggestions";

export default function Page() {
  return (
    <>
      <PageHeader
        title="Khám phá gu của bạn"
        description="Gợi ý Content-based từ bài hát bạn yêu thích."
      />
      <AuthGate>
        <SpotifySuggestions />
      </AuthGate>
    </>
  );
}
