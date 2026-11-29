import { useNavigate } from "react-router-dom";
import { ResumeSheet } from "@/components/resume/ResumeSheet";

/** /resume landed on directly (a pasted link). Opened from the home page it's an overlay instead. */
export default function Resume() {
  const navigate = useNavigate();
  return <ResumeSheet mode="page" origin={null} phase="enter" onClose={() => navigate("/")} />;
}
