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
import { Eye, EyeOff, UserPlus } from "lucide-react";
import { HomeButton } from "@/components/HomeButton";
import { api } from "@/lib/api";
import { useToast } from "@/hooks/use-toast";

const RegisterPage = () => {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [formData, setFormData] = useState({
    name: "",
    username: "",
    email: "",
    age: "",
    education: "",
    language: "",
    password: "",
    confirmPassword: "",
  });
  const navigate = useNavigate();
  const { toast } = useToast();

  const handleInputChange = (field: string, value: string) => {
    setFormData((prev) => ({ ...prev, [field]: value }));
  };

  const validateForm = (): string | null => {
    // Name validation
    if (!formData.name.trim()) {
      return "Full name is required";
    }
    if (formData.name.trim().length < 2) {
      return "Full name must be at least 2 characters";
    }
    if (formData.name.trim().length > 100) {
      return "Full name must be less than 100 characters";
    }

    // Email validation
    if (!formData.email.trim()) {
      return "Email is required";
    }
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(formData.email.trim())) {
      return "Please enter a valid email address";
    }

    // Username validation (if provided)
    if (formData.username.trim()) {
      const usernameRegex = /^[a-zA-Z0-9_]{3,20}$/;
      if (!usernameRegex.test(formData.username.trim())) {
        return "Username must be 3-20 characters and contain only letters, numbers, and underscores";
      }
    }

    // Age validation (if provided)
    if (formData.age.trim()) {
      const ageNum = Number(formData.age);
      if (isNaN(ageNum) || ageNum < 1 || ageNum > 150) {
        return "Age must be a number between 1 and 150";
      }
    }

    // Password validation
    if (!formData.password) {
      return "Password is required";
    }
    if (formData.password.length < 6) {
      return "Password must be at least 6 characters";
    }
    if (formData.password.length > 128) {
      return "Password must be less than 128 characters";
    }
    if (formData.password !== formData.confirmPassword) {
      return "Passwords do not match";
    }

    return null;
  };

  const handleRegister = async (e?: React.MouseEvent) => {
    e?.preventDefault();
    e?.stopPropagation();

    // Validate form
    const validationError = validateForm();
    if (validationError) {
      toast({
        title: "Validation Error",
        description: validationError,
        variant: "destructive",
      });
      return;
    }

    setIsLoading(true);

    try {
      // Generate username safely
      let username = formData.username.trim();
      if (!username && formData.email.trim()) {
        username = formData.email.trim().split("@")[0];
      }
      if (!username) {
        username = `user_${Date.now()}`; // Fallback username
      }

      const payload = {
        name: formData.name.trim(),
        username: username,
        email: formData.email.trim().toLowerCase(),
        password: formData.password,
        confirmPassword: formData.confirmPassword, // Send confirmPassword for backend validation
        age: formData.age.trim() ? Number(formData.age) : undefined,
        education: formData.education.trim() || "Student",
        language: formData.language.trim() || "English",
      };

      // Use direct registration (no OTP required)
      const response = await api.post("/register", payload);

      if (!response.data?.success) {
        const errorMsg =
          response.data?.message ||
          response.data?.msg ||
          "Registration failed. Please try again.";
        toast({
          title: "Registration Failed",
          description: errorMsg,
          variant: "destructive",
        });
        setIsLoading(false);
        return;
      }

      toast({
        title: "Account Created!",
        description:
          "Your account has been created successfully. Redirecting...",
        variant: "default",
      });

      // Store user info temporarily for profile creation
      localStorage.setItem(
        "tempUserData",
        JSON.stringify({
          name: payload.name,
          email: payload.email,
          age: payload.age,
          education: payload.education,
          language: payload.language,
          username: payload.username,
        })
      );

      // Wait for session to be established
      await new Promise((resolve) => setTimeout(resolve, 500));

      // Navigate to profile creation
      navigate("/create-profile");
    } catch (err: unknown) {
      const error = err as {
        response?: {
          status?: number;
          data?: { msg?: string; message?: string; success?: boolean };
        };
        message?: string;
        code?: string;
      };

      let errorMessage = "Registration failed. Please try again.";
      let errorTitle = "Registration Error";

      if (error?.response?.status === 409) {
        errorTitle = "Account Already Exists";
        errorMessage =
          error.response.data?.message ||
          error.response.data?.msg ||
          "This email or username is already registered. Please try logging in instead.";
      } else if (error?.response?.status === 400) {
        errorTitle = "Invalid Input";
        errorMessage =
          error.response.data?.message ||
          error.response.data?.msg ||
          "Please check your input and try again.";
      } else if (error?.response?.status === 500) {
        errorTitle = "Server Error";
        errorMessage =
          "Something went wrong on our end. Please try again later.";
      } else if (error?.response?.data?.message) {
        errorMessage = error.response.data.message;
      } else if (error?.response?.data?.msg) {
        errorMessage = error.response.data.msg;
      } else if (error?.message) {
        errorMessage = error.message;
      } else if (error?.code === "ERR_NETWORK") {
        errorTitle = "Network Error";
        errorMessage =
          "Unable to connect to the server. Please check your internet connection.";
      }

      toast({
        title: errorTitle,
        description: errorMessage,
        variant: "destructive",
      });
      console.error("Registration error:", error);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyPress = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !isLoading) {
      handleRegister();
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
            Join Edu Ginie
          </h1>
          <p className="text-xl text-muted-foreground">
            Start your AI-powered learning journey
          </p>
        </div>

        {/* Register Card */}
        <Card className="bg-gradient-card border-border glow-card">
          <CardHeader className="text-center">
            <CardTitle className="flex items-center justify-center text-2xl">
              <UserPlus className="mr-2 h-6 w-6 text-primary" />
              Create Account
            </CardTitle>
            <CardDescription>
              Fill in your details to get started
            </CardDescription>
          </CardHeader>
          <CardContent className="space-y-6">
            {/* Name Field */}
            <div className="space-y-2">
              <Label htmlFor="name">Full Name</Label>
              <Input
                id="name"
                type="text"
                placeholder="Your full name"
                value={formData.name}
                onChange={(e) => handleInputChange("name", e.target.value)}
                disabled={isLoading}
                className="bg-background/50 border-border focus:border-primary"
              />
            </div>

            {/* Username Field */}
            <div className="space-y-2">
              <Label htmlFor="username">Username (Optional)</Label>
              <Input
                id="username"
                type="text"
                placeholder="yourusername"
                value={formData.username}
                onChange={(e) => handleInputChange("username", e.target.value)}
                disabled={isLoading}
                className="bg-background/50 border-border focus:border-primary"
              />
            </div>

            {/* Email Field */}
            <div className="space-y-2">
              <Label htmlFor="email">Email</Label>
              <Input
                id="email"
                type="email"
                placeholder="your@email.com"
                value={formData.email}
                onChange={(e) => handleInputChange("email", e.target.value)}
                disabled={isLoading}
                className="bg-background/50 border-border focus:border-primary"
              />
            </div>

            {/* Age Field */}
            <div className="space-y-2">
              <Label htmlFor="age">Age (Optional)</Label>
              <Input
                id="age"
                type="number"
                placeholder="18"
                value={formData.age}
                onChange={(e) => handleInputChange("age", e.target.value)}
                disabled={isLoading}
                className="bg-background/50 border-border focus:border-primary"
              />
            </div>

            {/* Education Field */}
            <div className="space-y-2">
              <Label htmlFor="education">Education (Optional)</Label>
              <Input
                id="education"
                type="text"
                placeholder="e.g., BSc 2nd Year"
                value={formData.education}
                onChange={(e) => handleInputChange("education", e.target.value)}
                disabled={isLoading}
                className="bg-background/50 border-border focus:border-primary"
              />
            </div>

            {/* Language Field */}
            <div className="space-y-2">
              <Label htmlFor="language">Language (Optional)</Label>
              <Input
                id="language"
                type="text"
                placeholder="English"
                value={formData.language}
                onChange={(e) => handleInputChange("language", e.target.value)}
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
                  placeholder="Create a strong password"
                  value={formData.password}
                  onChange={(e) =>
                    handleInputChange("password", e.target.value)
                  }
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

            {/* Confirm Password Field */}
            <div className="space-y-2">
              <Label htmlFor="confirmPassword">Confirm Password</Label>
              <div className="relative">
                <Input
                  id="confirmPassword"
                  type={showConfirmPassword ? "text" : "password"}
                  placeholder="Confirm your password"
                  value={formData.confirmPassword}
                  onChange={(e) =>
                    handleInputChange("confirmPassword", e.target.value)
                  }
                  onKeyPress={handleKeyPress}
                  disabled={isLoading}
                  className="bg-background/50 border-border focus:border-primary pr-10"
                />
                <Button
                  type="button"
                  variant="ghost"
                  size="sm"
                  className="absolute right-0 top-0 h-full px-3 py-2 hover:bg-transparent"
                  onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                  disabled={isLoading}
                >
                  {showConfirmPassword ? (
                    <EyeOff className="h-4 w-4 text-muted-foreground" />
                  ) : (
                    <Eye className="h-4 w-4 text-muted-foreground" />
                  )}
                </Button>
              </div>
            </div>

            {/* Register Button */}
            <Button
              type="button"
              onClick={handleRegister}
              disabled={isLoading}
              className="w-full bg-gradient-primary hover:opacity-90 glow-feature text-lg py-3"
            >
              {isLoading ? "Creating Account..." : "Create Account"}
            </Button>

            {/* Login Link */}
            <div className="text-center">
              <span className="text-muted-foreground">
                Already have an account?{" "}
              </span>
              <Link
                to="/login"
                className="text-primary hover:text-primary/80 font-medium story-link"
              >
                Sign In
              </Link>
            </div>
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default RegisterPage;
