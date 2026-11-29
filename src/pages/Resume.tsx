import { useNavigate } from "react-router-dom";
import { ResumeSheet } from "@/components/resume/ResumeSheet";
import type { ResumeExitState } from "@/lib/resume";

/** /resume landed on directly (a pasted link). Opened from the home page it's an overlay instead. */
export default function Resume() {
  const navigate = useNavigate();
  const onClose = () => {
    // Don't let the first-visit loading animation play over the closing sheet.
    try {
      sessionStorage.setItem("ajh:galton-intro", "1");
    } catch {
      /* storage blocked: the intro may play, nothing breaks */
    }
    const state: ResumeExitState = { resumeExit: "panel" };
    navigate("/", { replace: true, state });
  };
  return <ResumeSheet mode="page" origin={null} phase="enter" onClose={onClose} />;
}
