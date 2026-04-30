inlets = 2
outlets = 4

// source vector
x = 0
y = 0

// speaker vectors
var s1x = 1,  s1y = 1; // front right
var s2x = -1, s2y = 1; // front left
var s3x = -1, s3y = -1; // back left
var s4x = 1,  s4y = -1; // back right

function msg_float(n) {
	if (this.inlet === 0) {
		x = n;
	} else {
		y = n;
	}
	
	// vector subtraction for distance
	var ax = s1x - x, ay = s1y - y;
	var bx = s2x - x, by = s2y - y;
	var cx = s3x - x, cy = s3y - y;
	var dx = s4x - x, dy = s4y - y;
	
	// distance (magnitude)
	var g1m = Math.sqrt(ax * ax + ay * ay);
	var g2m = Math.sqrt(bx * bx + by * by);
	var g3m = Math.sqrt(cx * cx + cy * cy);
	var g4m = Math.sqrt(dx * dx + dy * dy);
	
	// inverse sq
	var g1is = 1 / (g1m * g1m);
	var g2is = 1 / (g2m * g2m);
	var g3is = 1 / (g3m * g3m);
	var g4is = 1 / (g4m * g4m);
	
	// bounded
	var g1 = sigmoid(g1is);
	var g2 = sigmoid(g2is);
	var g3 = sigmoid(g3is);
	var g4 = sigmoid(g4is);
	
	// clockwise
	// front left
	outlet(0, g2);
	// front right
	outlet(1, g1);
	// back right
	outlet(2, g4);
	// back left
	outlet(3, g3);
}

function sigmoid(x) {
	// logistic
	return 2 / (1 + Math.exp(-1 * x)) - 1;
	
	// arctan
	// return 2 / Math.PI * Math.atan(x);
}