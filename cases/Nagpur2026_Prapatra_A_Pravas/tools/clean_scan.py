import cv2, numpy as np
U='/root/.claude/uploads/c132dbf6-feaf-539c-9289-15eb50ea20c6/'
J=[('d00783c8-image.jpg',[(135,440),(822,457),(812,1293),(106,1287)],(110,20,30,30)),
   ('c8117886-image.jpg',[(100,197),(855,183),(857,1170),(98,1172)],(30,20,30,30)),
   ('a5a15170-image.jpg',[(30,318),(838,333),(850,487),(20,462)],(30,20,45,30))]
S=3  # upscale
for k,(f,q,(mt,ml,mr,mb)) in enumerate(J):
    im=cv2.imread(U+f)
    q=np.float32(q)
    W=int(max(np.linalg.norm(q[1]-q[0]),np.linalg.norm(q[2]-q[3])))*S
    H=int(max(np.linalg.norm(q[3]-q[0]),np.linalg.norm(q[2]-q[1])))*S
    dst=np.float32([[ml*S,mt*S],[ml*S+W,mt*S],[ml*S+W,mt*S+H],[ml*S,mt*S+H]])
    M=cv2.getPerspectiveTransform(q,dst)
    out=cv2.warpPerspective(im,M,(W+(ml+mr)*S,H+(mt+mb)*S),flags=cv2.INTER_CUBIC,borderValue=(255,255,255))
    # background normalisation
    bg=cv2.medianBlur(cv2.dilate(out,np.ones((15,15),np.uint8)),51)
    n=cv2.divide(out,bg,scale=255)
    n=np.clip((n.astype(np.float32)-110)*255/(255-110),0,255).astype(np.uint8)
    # whiten near-white
    g=cv2.cvtColor(n,cv2.COLOR_BGR2GRAY); n[g>215]=255
    cv2.imwrite(f'p{k}.png',n)
    print(k,n.shape)

# masks: (left,top,right,bottom) extra keep-margins in original px around the table
K=[(12,12,12,14),(14,22,14,14),(14,14,44,14)]
import pymupdf
doc=pymupdf.open()
for k,(f,q,(mt,ml,mr,mb)) in enumerate(J):
    n=cv2.imread(f'p{k}.png'); h,w=n.shape[:2]
    a,b,c,d=K[k]
    x0=(ml-a)*S; y0=(mt-b)*S; x1=w-(mr-c)*S; y1=h-(mb-d)*S
    m=np.zeros((h,w),bool); m[max(y0,0):y1, max(x0,0):x1]=True
    if k==0:  # header line "प्रपत्र “अ”"
        m[0:(mt-15)*S, int(w*0.36):int(w*0.60)]=True
    n[~m]=255
    if k==1:  # strip grey remote-control edge above the table, keep blue ink
        hsv=cv2.cvtColor(n,cv2.COLOR_BGR2HSV); top=n[:84]; sat=hsv[:84,:,1]
        top[sat<60]=255; n[:84]=top
    if k==2:  # strip dark background beyond the table's right border, keep blue ink
        xr=(ml*S)+int(np.linalg.norm(np.float32(q[1])-np.float32(q[0])))*S+30*S
        hsv=cv2.cvtColor(n,cv2.COLOR_BGR2HSV); r=n[:,xr:]; r[hsv[:,xr:,1]<60]=255; n[:,xr:]=r
    cv2.imwrite(f'f{k}.png',n)
    page=doc.new_page(width=595,height=842)
    mg=36; avail_w=595-2*mg; sc=avail_w/w; ph=h*sc
    if ph>842-2*mg: sc=(842-2*mg)/h; avail_w=w*sc; ph=842-2*mg
    x=(595-avail_w)/2
    page.insert_image(pymupdf.Rect(x,mg,x+avail_w,mg+ph),filename=f'f{k}.png')
doc.save('Prapatra_A_Nagpur_2026_clean_scan.pdf',deflate=True,garbage=3)
