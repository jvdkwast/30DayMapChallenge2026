import cv2, numpy as np
M = 840
st = cv2.resize(cv2.imread("/mnt/user-data/uploads/8955a9c7-image.png"), (M, M), interpolation=cv2.INTER_AREA)
f1 = cv2.resize(cv2.imread("in/Day140001.jpg"), (M, M), interpolation=cv2.INTER_AREA)
sift = cv2.SIFT_create(6000)
g = lambda im: cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
k1, d1 = sift.detectAndCompute(g(st), None); k2, d2 = sift.detectAndCompute(g(f1), None)
m = cv2.BFMatcher().knnMatch(d1, d2, k=2)
good = [a for a, b in m if a.distance < 0.75 * b.distance]
p1 = np.float32([k1[a.queryIdx].pt for a in good]); p2 = np.float32([k2[a.trainIdx].pt for a in good])
H, inl = cv2.findHomography(p1, p2, cv2.RANSAC, 3.0)
print(len(good), int(inl.sum())); print(H)
np.save("H.npy", H)
w = cv2.warpPerspective(st, H, (M, M), borderValue=(234, 239, 241))
cv2.imwrite("reg_check.jpg", np.hstack([cv2.addWeighted(w, .5, f1, .5, 0), f1]))
