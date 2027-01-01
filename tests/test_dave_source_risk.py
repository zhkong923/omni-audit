import unittest
import numpy as np
from scripts.dave_source_risk import aggregate, envelope, leave_out, weights


class Risk(unittest.TestCase):
    def test_cluster_exclusion(self):
        x = np.array([[[0., 1.]], [[0., 1.]], [[1., 0.]]])
        s, n = aggregate(x, np.array([0, 0, 1]))
        wins, risk = leave_out(s, n, np.ones(1))
        np.testing.assert_equal(wins, [1, 1])
        self.assertEqual(risk, 1.)

    def test_tie(self):
        x = np.array([[[0., 1.]], [[0., 0.]]])
        s, n = aggregate(x, np.array([0, 1]))
        wins, risk = leave_out(s, n, np.ones(1))
        np.testing.assert_equal(wins, [1.5, .5])
        self.assertEqual(risk, .25)

    def test_empty(self):
        with self.assertRaises(ValueError):
            leave_out(np.zeros((1, 4, 6)), np.ones((1, 4)), weights(1))

    def test_missing_cell(self):
        with self.assertRaises(ValueError):
            aggregate(np.array([[[1., np.nan]]]), np.array([0]))

    def test_switch(self):
        rates = np.array([[0., .5], [.25, 0.], [0., 0.], [0., 0.]])
        self.assertEqual(envelope(rates), [(0., (0,)), (2., (1,))])
        np.testing.assert_allclose(weights(1), [.9, .9, .25, .25])
