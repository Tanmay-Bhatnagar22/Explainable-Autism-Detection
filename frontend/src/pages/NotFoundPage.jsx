import { Link } from "react-router-dom";
import { AlertCircle } from "lucide-react";
import { Button } from "../components/ui/Button";
import { Card, CardContent } from "../components/ui/Card";

export function NotFoundPage() {
  return (
    <Card className="mx-auto max-w-lg text-center">
      <CardContent className="space-y-4 py-10">
        <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-full bg-[#F1F5F9] text-[#64748B]">
          <AlertCircle className="h-6 w-6" aria-hidden="true" />
        </div>
        <div className="space-y-1">
          <h1 className="text-xl font-bold text-[#0F172A]">Page Not Found</h1>
          <p className="text-sm text-[#475569]">
            The requested route does not exist in this research demonstration.
          </p>
        </div>
        <Link to="/">
          <Button variant="primary">Return to Home</Button>
        </Link>
      </CardContent>
    </Card>
  );
}
