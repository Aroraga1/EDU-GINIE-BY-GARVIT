import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Button } from "@/components/ui/button";
import {
  Card,
  CardContent,
  CardDescription,
  CardHeader,
  CardTitle,
} from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Eye, EyeOff, LogIn, UserPlus } from "lucide-react";
import { HomeButton } from "@/components/HomeButton";
import { login, checkProfileExists } from "@/lib/api";
import { useToast } from "@/hooks/use-toast";

const LoginPage = () => {
  const [showPassword, setShowPassword] = useState(false);
  const [identifier, setIdentifier] = useState("");
  const [password, setPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const navigate = useNavigate();
  const { toast } = useToast();

  const handleLogin = async () => {
    // Validation
    if (!identifier.trim()) {
      toast({
        title: "Input Required",
        description: "Please enter your email or username",
        variant: "destructive",
      });
      return;
    }

    if (identifier.trim().length < 3) {
      toast({
        title: "Invalid Input",
        description: "Email or username must be at least 3 characters",
        variant: "destructive",
      });
      return;
    }

    if (!password) {
      toast({
        title: "Password Required",
        description: "Please enter your password",
        variant: "destructive",
      });
      return;
    }

    if (password.length < 1) {
      toast({
        title: "Password Required",
        description: "Password cannot be empty",
        variant: "destructive",
      });
      return;
    }

    setIsLoading(true);

    try {
      const loginResponse = await login(identifier.trim(), password);

      if (!loginResponse?.success) {
        const errorMsg =
          loginResponse?.message ||
          "Login failed. Please check your credentials and try again.";
        toast({
          title: "Login Failed",
          description: errorMsg,
          variant: "destructive",
        });
        setIsLoading(false);
        return;
      }

      toast({
        title: "Welcome Back!",
        description: "You've been successfully logged in.",
        variant: "default",
      });

      // Wait for session to be established
      await new Promise((resolve) => setTimeout(resolve, 500));

      // Check if user has a profile
      const profileResponse = await checkProfileExists();

      if (profileResponse?.success && profileResponse?.profile) {
        navigate("/profile");
      } else {
        navigate("/create-profile");
      }
    } catch (err: unknown) {
      const error = err as {
        response?: {
          status?: number;
          data?: { msg?: string; message?: string; success?: boolean };
        };
        message?: string;
        code?: string;
      };

      let errorMessage = "Login failed. Please try again.";
      let errorTitle = "Login Error";

      if (error?.response?.status === 401) {
        errorTitle = "Invalid Credentials";
        errorMessage =
          error.response.data?.message ||
          error.response.data?.msg ||
          "Invalid email, username, or password. Please check your credentials and try again.";
      } else if (error?.response?.status === 400) {
        errorTitle = "Invalid Input";
        errorMessage =
          error.response.data?.message ||
          error.response.data?.msg ||
          "Please check your input and try again.";
      } else if (error?.response?.status === 500) {
        errorTitle = "Server Error";
        errorMessage = "Something went wrong on our end. Please try again later.";
      } else if (error?.response?.data?.message) {
        errorMessage = error.response.data.message;
      } else if (error?.response?.data?.msg) {
        errorMessage = error.response.data.msg;
      } else if (error?.message) {
        errorMessage = error.message;
      } else if (error?.code === "ERR_NETWORK") {
        errorTitle = "Network Error";
        errorMessage = "Unable to connect to the server. Please check your internet connection.";
      }

      toast({
        title: errorTitle,
        description: errorMessage,
        variant: "destructive",
      });
      console.error("Login error:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !isLoading) {
      handleLogin();
    }
  };

  return (
    <div className="min-h-screen bg-gradient-hero flex items-center justify-center p-6">
      {/* Navigation */}
      <div className="absolute top-6 left-6">
        <HomeButton
          variant="outline"
          className="border-primary text-primary hover:bg-primary/10"
        />
      </div>

      <div className="w-full max-w-md">
        {/* Header */}
        <div className="text-center mb-8">
          <h1 className="text-4xl font-bold mb-4 text-gradient">
            Welcome Back
          </h1>
          <p className="text-xl text-muted-foreground">
            Continue your learning journey
          </p>
        </div>

        {/* Login Card */}
        <Card className="bg-gradient-card border-border glow-card">
          <CardHeader className="text-center">
            <CardTitle className="flex items-center justify-center text-2xl">
              <LogIn className="mr-2 h-6 w-6 text-primary" />
              Sign In
            </CardTitle>
            <CardDescription>
              Enter your credentials to access your account
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Email or Username Field */}
            <div className="space-y-2">
              <Label htmlFor="identifier">Email or Username</Label>
              <Input
                id="identifier"
                type="text"
                placeholder="email or username"
                value={identifier}
                onChange={(e) => setIdentifier(e.target.value)}
                onKeyPress={handleKeyPress}
                disabled={isLoading}
                className="bg-background/50 border-border focus:border-primary"
              />
            </div>

            {/* Password Field */}
            <div className="space-y-2">
              <Label htmlFor="password">Password</Label>
              <div className="relative">
                <Input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  placeholder="Enter your password"
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  onKeyPress={handleKeyPress}
                  disabled={isLoading}
                  className="bg-background/50 border-border focus:border-primary pr-10"
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                  onClick={() => setShowPassword(!showPassword)}
                  disabled={isLoading}
                >
                  {showPassword ? (
                    <EyeOff className="h-4 w-4 text-muted-foreground" />
                  ) : (
                    <Eye className="h-4 w-4 text-muted-foreground" />
                  )}
                </Button>
              </div>
            </div>

            {/* Login Button */}
            <Button
              onClick={handleLogin}
              disabled={isLoading}
              className="w-full bg-gradient-primary hover:opacity-90 glow-feature text-lg py-3"
            >
              {isLoading ? "Signing in..." : "Sign In"}
            </Button>

            {/* Register Link */}
            <div className="text-center">
              <span className="text-muted-foreground">
                Don't have an account?{" "}
              </span>
              <Link
                to="/register"
                className="text-primary hover:text-primary/80 font-medium story-link"
              >
                Create Account
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default LoginPage;
