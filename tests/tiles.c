// Draws off screen like a menu (rectangles, partial redraws, a copy through a texture), reads back and compares every pixel with a CPU copy.
// cc -O2 tiles.c -o tiles -lEGL -lGLESv2 -lm ; FD_MESA_DEBUG=gmem ./tiles 4 gmem   (seconds, label)
#include <EGL/egl.h>
#include <EGL/eglext.h>
#include <GLES3/gl3.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#define MW 1696
#define MH 1200
static unsigned g; static unsigned al(unsigned n){g=g*1103515245u+12345u;return (g>>16)%n;}
static double t(void){struct timespec s;clock_gettime(CLOCK_MONOTONIC,&s);return s.tv_sec*1e3+s.tv_nsec/1e6;}
static GLuint sh(GLenum k,const char*s){GLuint o=glCreateShader(k);glShaderSource(o,1,&s,0);glCompileShader(o);GLint r;glGetShaderiv(o,GL_COMPILE_STATUS,&r);if(!r){char b[500];glGetShaderInfoLog(o,500,0,b);puts(b);exit(1);}return o;}
static unsigned *A,*B,*L,*I; static int W,H; static GLuint p,uP,uC,uT,uS;
static void quad(int x,int y,int w,int h,unsigned c,int tex){glUniform4f(uP,2.f*x/W-1,2.f*y/H-1,2.f*w/W,2.f*h/H);glUniform4f(uC,(c&255)/255.f,(c>>8&255)/255.f,(c>>16&255)/255.f,1);glUniform1i(uS,tex);glDrawArrays(GL_TRIANGLE_STRIP,0,4);}
static void cpu(unsigned*d,int x,int y,int w,int h,unsigned c,int sx,int sy,int sw,int sh_){for(int j=y;j<y+h;j++)if(j>=sy&&j<sy+sh_&&j<H)for(int i=x;i<x+w;i++)if(i>=sx&&i<sx+sw&&i<W)d[j*W+i]=c|0xff000000u;}
int main(int c,char**v){double dur=atof(v[1])*1e3;const char*nom=v[2];
 PFNEGLGETPLATFORMDISPLAYEXTPROC gp=(void*)eglGetProcAddress("eglGetPlatformDisplayEXT");EGLDisplay d=gp(EGL_PLATFORM_SURFACELESS_MESA,EGL_DEFAULT_DISPLAY,0);if(!eglInitialize(d,0,0)){puts("no display");return 1;}
 eglBindAPI(EGL_OPENGL_ES_API);EGLint at[]={EGL_CONTEXT_CLIENT_VERSION,3,EGL_NONE};EGLContext x=eglCreateContext(d,EGL_NO_CONFIG_KHR,0,at);if(!eglMakeCurrent(d,0,0,x)){puts("no context");return 1;}
 const char*r=(const char*)glGetString(GL_RENDERER);if(strstr(r,"llvmpipe")){puts("software rendering: test is meaningless");return 1;}
 p=glCreateProgram();glAttachShader(p,sh(GL_VERTEX_SHADER,"#version 300 es\nuniform vec4 P;void main(){vec2 q=vec2(gl_VertexID&1,gl_VertexID>>1);gl_Position=vec4(P.xy+q*P.zw,0,1);}"));
 glAttachShader(p,sh(GL_FRAGMENT_SHADER,"#version 300 es\nprecision highp float;uniform vec4 C;uniform int S;uniform sampler2D T;out vec4 o;void main(){o=S==1?vec4(texelFetch(T,ivec2(gl_FragCoord.xy),0).rgb,1.):C;}"));glLinkProgram(p);glUseProgram(p);uP=glGetUniformLocation(p,"P");uC=glGetUniformLocation(p,"C");uS=glGetUniformLocation(p,"S");GLuint va;glGenVertexArrays(1,&va);glBindVertexArray(va);glEnable(GL_SCISSOR_TEST);
 A=malloc(MW*MH*4);B=malloc(MW*MH*4);L=malloc(MW*MH*4);unsigned long img=0,bad=0,pts=0;double t0=t(),dess=0;int dit=0;
 for(unsigned n=0;t()-t0<dur;n++){g=n*7919+1;static const int T[][2]={{685,517},{1696,1200},{1920,1080},{568,408},{1696,62},{960,1034}};int k=al(6);W=T[k][0];H=T[k][1];if(W>MW)W=MW;
  GLuint tx[2],fb[2];glGenTextures(2,tx);glGenFramebuffers(2,fb);for(int i=0;i<2;i++){glBindTexture(GL_TEXTURE_2D,tx[i]);glTexStorage2D(GL_TEXTURE_2D,1,GL_RGBA8,W,H);glTexParameteri(GL_TEXTURE_2D,GL_TEXTURE_MIN_FILTER,GL_NEAREST);glBindFramebuffer(GL_FRAMEBUFFER,fb[i]);glFramebufferTexture2D(GL_FRAMEBUFFER,GL_COLOR_ATTACHMENT0,GL_TEXTURE_2D,tx[i],0);}
  glViewport(0,0,W,H);int passes=1+al(5);double a=t();
  for(int q=0;q<passes;q++){int sx=0,sy=0,sw=W,sh2=H;if(q){sx=al(W/2);sy=al(H/2);sw=1+al(W-sx);sh2=1+al(H-sy);}
   glBindFramebuffer(GL_FRAMEBUFFER,fb[0]);glScissor(sx,sy,sw,sh2);if(!q){unsigned b=al(1<<24);glClearColor((b&255)/255.f,(b>>8&255)/255.f,(b>>16&255)/255.f,1);glClear(GL_COLOR_BUFFER_BIT);cpu(A,0,0,W,H,b,0,0,W,H);}
   int nb=5+al(120);for(int i=0;i<nb;i++){int X=al(W),Y=al(H),w=1+al(W-X),h=1+al(H-Y);if(al(3)){w=1+w%64;h=1+h%48;}unsigned b=al(1<<15)<<9^al(1<<15);b&=0xffffff;quad(X,Y,w,h,b,0);cpu(A,X,Y,w,h,b,sx,sy,sw,sh2);}
   if(al(2)){glBindFramebuffer(GL_FRAMEBUFFER,fb[1]);glBindTexture(GL_TEXTURE_2D,tx[0]);if(!q)glScissor(0,0,W,H);quad(0,0,W,H,0,1);if(al(2))glFlush();}}
  glBindFramebuffer(GL_FRAMEBUFFER,fb[1]);glBindTexture(GL_TEXTURE_2D,tx[0]);glScissor(0,0,W,H);quad(0,0,W,H,0,1);glReadPixels(0,0,W,H,GL_RGBA,GL_UNSIGNED_BYTE,L);dess+=t()-a;
  unsigned long f=0;int x0=W,y0=H,x1=0,y1=0;for(int i=0;i<W*H;i++)if(L[i]!=A[i]){f++;int X=i%W,Y=i/W;if(X<x0)x0=X;if(X>x1)x1=X;if(Y<y0)y0=Y;if(Y>y1)y1=Y;}
  img++;if(f){bad++;pts+=f;if(dit++<4)printf("   wrong: image %u, %dx%d, %lu pixels, area %d,%d -> %d,%d, %d passes\n",n,W,H,f,x0,y0,x1,y1,passes);}
  glDeleteFramebuffers(2,fb);glDeleteTextures(2,tx);}
 printf("%-10s %lu images, %lu wrong (%.2f %%), %lu wrong pixels, %.2f ms per image | %s\n",nom,img,bad,100.*bad/img,pts,dess/img,r);return 0;}
